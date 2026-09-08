import paramiko
from getpass import getpass
import logging
import time
import os
import io
import sys
import json
import webbrowser
import re
import subprocess

import jwt
import requests

from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

# Uncomment and modify if you want to use GitHub App authentication
# from github_connect import connect_github_app

# Set up logging
logging.basicConfig(level=logging.INFO)

# Where we remember tunnels we've submitted, so a second run of this
# script can list what's already up instead of colliding with it.
SESSION_STATE_FILE = 'tunnel_sessions.json'


def load_sessions():
    if not os.path.exists(SESSION_STATE_FILE):
        return {}
    try:
        with open(SESSION_STATE_FILE, 'r') as f:
            return json.load(f)
    except Exception as e:
        logging.warning(f'Could not read {SESSION_STATE_FILE}, starting fresh: {e}')
        return {}


def save_sessions(sessions):
    with open(SESSION_STATE_FILE, 'w') as f:
        json.dump(sessions, f, indent=2)


def get_user_squeue(ssh, username):
    """Single squeue call -> {job_id: {job_name, state, node}} for all of the user's jobs."""
    stdin, stdout, stderr = ssh.exec_command(f'squeue -u {username} -h -o "%i %j %T %N"')
    jobs = {}
    for line in stdout.readlines():
        parts = line.split()
        if len(parts) >= 3:
            job_id, job_name, state = parts[0], parts[1], parts[2]
            node = parts[3] if len(parts) > 3 else ''
            jobs[job_id] = {'job_name': job_name, 'state': state, 'node': node}
    return jobs


def refresh_sessions(ssh, username, sessions):
    """Drop tracked sessions whose slurm job is no longer in squeue (finished/cancelled)."""
    current = get_user_squeue(ssh, username)
    active = {}
    for job_id, info in sessions.items():
        if job_id in current:
            info['state'] = current[job_id]['state']
            info['node'] = current[job_id]['node']
            active[job_id] = info
        else:
            logging.info(
                f"Job {job_id} ({info.get('job_name')}) is no longer in squeue; "
                f"removing it from tracked tunnels."
            )
    return active


def copy_to_clipboard(text):
    """Copy text to the clipboard. pyperclip if installed (works on macOS, Windows and
    Linux), otherwise the platform's own command line tool. Purely a convenience -- the
    code is always printed as well, so a failure here is only a warning."""
    try:
        import pyperclip
        pyperclip.copy(text)
        logging.info('Authentication code copied to clipboard via pyperclip.')
        return
    except Exception:
        pass

    if sys.platform == 'darwin':
        candidates = [['pbcopy']]
    elif sys.platform.startswith('win'):
        candidates = [['clip']]
    else:
        candidates = [
            ['xclip', '-selection', 'clipboard'],
            ['xsel', '--clipboard', '--input'],
            ['wl-copy'],
        ]

    for cmd in candidates:
        try:
            subprocess.run(cmd, input=text.encode('utf-8'), check=True)
            logging.info(f'Authentication code copied to clipboard via {cmd[0]}.')
            return
        except Exception:
            continue

    logging.warning(
        'Could not copy the authentication code to the clipboard '
        '(install pyperclip for cross-platform support); copy it from the output below.'
    )


def copy_and_open(link, auth_code):
    """Copy the auth code to the clipboard and open the authenticated tunnel link."""
    copy_to_clipboard(auth_code)

    # Use the exact link that code-server printed, just append the auth code
    sep = '&' if '?' in link else '?'
    auth_url = f'{link}{sep}code={auth_code}'
    webbrowser.open(auth_url)
    logging.info('Opened the authenticated link in the default web browser.')
    print(f'Authentication code: {auth_code}')


def connect_ssh(hostname, username, private_key_path):
    # Create a new SSH client
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    if private_key_path:  # Check if the private key path is provided
        try:
            key_passphrase = getpass('Enter your key password: ')
            private_key = paramiko.Ed25519Key.from_private_key_file(private_key_path, password=key_passphrase)
            ssh.connect(hostname, username=username, pkey=private_key)
            logging.info('Successfully connected to the server using private key.')
        except Exception as e:
            logging.error('Failed to connect to the server with private key.')
            logging.error(e)
            try:
                ssh.close()
            except Exception:
                pass
            exit()
    else:  # If no private key, attempt connection without it
        try:
            ssh.connect(hostname, username=username, password=getpass('Enter your password: '))
            logging.info('Successfully connected to the server with a password.')
        except Exception as e:
            logging.error(e)
            logging.error('Failed to connect to the server with password. Maybe wrong password?')
            try:
                ssh.close()
            except Exception:
                pass
            exit()

    return ssh


def start_new_tunnel(ssh, username, remote_sbatch_script_path, local_script_directory):
    bash_scripts = [f for f in os.listdir(local_script_directory) if f.endswith('.sh')]
    if not bash_scripts:
        logging.error(f'No bash scripts found in the {local_script_directory} directory.')
        exit()

    # Prompt the user to choose a script
    print("Available tunnel scripts:")
    for i, script in enumerate(bash_scripts, start=1):
        print(f"{i}. {script}")
    script_choice = int(input("Enter the number of the script you want to upload and execute: ")) - 1
    if script_choice < 0 or script_choice >= len(bash_scripts):
        logging.error('Invalid script choice.')
        exit()

    chosen_script = bash_scripts[script_choice]
    logging.info(f'Chosen script: {chosen_script}')
    local_tunnel_script_path = os.path.join(local_script_directory, chosen_script)

    # Unique job name per submission so several tunnels can run side by side
    # without clashing in squeue or in the tracked session list.
    job_name = f"code-server-{time.strftime('%Y%m%d-%H%M%S')}"
    label = input("Optional label to append to this tunnel's name (press enter to skip): ").strip()
    tunnel_name = re.sub(r'[^A-Za-z0-9_-]', '', label) if label else ''
    if tunnel_name:
        job_name += f"-{tunnel_name}"

    # Give this submission its own remote script path too, so concurrent
    # invocations of this launcher never overwrite each other's uploaded file.
    base, ext = os.path.splitext(remote_sbatch_script_path)
    remote_script_path = f"{base}_{job_name}{ext}"

    # Upload the tunnel script. Normalise CRLF to LF on the way: a checkout on Windows
    # (git's core.autocrlf) otherwise uploads CRLF, and bash on the cluster then fails with
    # "$'\r': command not found" and may misread the #SBATCH directives.
    with open(local_tunnel_script_path, 'rb') as f:
        script_bytes = f.read().replace(b'\r\n', b'\n')

    sftp = ssh.open_sftp()
    try:
        sftp.putfo(io.BytesIO(script_bytes), remote_script_path)
        logging.info(f'Successfully uploaded the tunnel script to {remote_script_path}.')
    except Exception as e:
        logging.error('Failed to upload the tunnel script.')
        logging.error(e)
        exit()
    finally:
        sftp.close()

    # Submit, overriding the script's own #SBATCH --job-name so every
    # concurrent tunnel gets a distinct, identifiable name in squeue. When a
    # label was given, also pass it through as $NAME so the remote script can
    # use it as the tunnel's registered name and fold it into the log filename.
    # --export must include ALL or sbatch stops exporting the rest of the
    # submission environment.
    sbatch_cmd = f'sbatch --job-name={job_name}'
    if tunnel_name:
        sbatch_cmd += f' --export=ALL,NAME={tunnel_name}'
    sbatch_cmd += f' {remote_script_path}'

    try:
        stdin, stdout, stderr = ssh.exec_command(sbatch_cmd)
        sbatch_out = stdout.readlines()
        sbatch_err = stderr.readlines()
        logging.info('Output from sbatch: ' + str(sbatch_out))
        logging.info('Error from sbatch: ' + str(sbatch_err))
    except Exception as e:
        logging.error('Failed to submit to slurm.')
        logging.error(e)
        exit()

    job_id = None
    for line in sbatch_out:
        match = re.search(r'Submitted batch job (\d+)', line)
        if match:
            job_id = match.group(1)
            break

    if not job_id:
        logging.error('Could not determine the submitted job id from sbatch output.')
        exit()

    logging.info(f'Submitted job {job_id} ({job_name}).')

    # The output file is keyed by SLURM_JOB_ID (see tunnel_scripts/*.sh), which
    # is unique by construction -- no need to guess which squeue row is "ours".
    # When $NAME was passed through, the remote script folds it into the
    # filename too, so mirror that here.
    output_filename = f'tunnel_output_{job_id}_{tunnel_name}.log' if tunnel_name else f'tunnel_output_{job_id}.log'
    remote_output_path = f'/cluster/home/{username}/{output_filename}'
    local_output_path = os.path.join(os.getcwd(), output_filename)

    # Wait for the job's tunnel output file to appear, logging slurm state
    # transitions (e.g. PENDING -> RUNNING, and the assigned node) as we go.
    last_state = None
    while True:
        current = get_user_squeue(ssh, username)
        info = current.get(job_id)
        if info and info['state'] != last_state:
            node_suffix = f" on node {info['node']}" if info['node'] and '(' not in info['node'] else ''
            logging.info(f"Job {job_id} state: {info['state']}{node_suffix}")
            last_state = info['state']

        try:
            sftp = ssh.open_sftp()
            sftp.get(remote_output_path, local_output_path)
            logging.info('Output file retrieved successfully.')
            break
        except FileNotFoundError:
            logging.info('Waiting for output file to be generated...')
            time.sleep(10)
        finally:
            sftp.close()

    node = get_user_squeue(ssh, username).get(job_id, {}).get('node', '')

    # Read the output file to extract the link and authentication code
    try:
        with open(local_output_path, 'r') as f:
            content = f.read()
            match = re.search(r'log into\s+(https?://\S+)\s+and use code\s+(\S+)', content)
            if match:
                link = match.group(1)
                auth_code = match.group(2)
                logging.info('Successfully extracted the link and authentication code.')
            else:
                logging.error("Could not extract link and authentication code")
                exit()
    except Exception as e:
        logging.error('Failed to read the output file.')
        logging.error(e)
        exit()

    sessions = load_sessions()
    sessions[job_id] = {
        'job_name': job_name,
        'script': chosen_script,
        'submitted_at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'node': node,
        'link': link,
        'auth_code': auth_code,
        'remote_output_path': remote_output_path,
    }
    save_sessions(sessions)

    try:
        copy_and_open(link, auth_code)
    except Exception as e:
        logging.error('Failed to open the authenticated link.')
        logging.error(e)


def reopen_tunnel(info):
    link = info.get('link')
    auth_code = info.get('auth_code')
    if not link or not auth_code:
        logging.error('No stored link/auth code for this tunnel; check the cluster output file manually.')
        return
    try:
        copy_and_open(link, auth_code)
    except Exception as e:
        logging.error('Failed to open the authenticated link.')
        logging.error(e)


def main():
    #################### CONFIGURE YOUR SETTINGS HERE #########################

    # Path to your SSH private key (leave empty if using password authentication)
    # Example: '/Users/yourusername/.ssh/id_ed25519_euler'
    private_key_path = ''

    # Your username on the remote server
    username = ''  # REQUIRED: Enter your username here

    # Remote path where the sbatch script will be uploaded
    # Make sure this directory exists on the remote server
    # Every submission gets its own copy, suffixed with the job name, so
    # concurrent tunnels never overwrite each other's uploaded script.
    # Example: '/cluster/project/yourgroup/yourusername/software/code_server/tunnel_tmp.sh'
    remote_sbatch_script_path = ''  # REQUIRED: Enter your remote path here

    # Hostname of the server. NOTE: paramiko does not read ~/.ssh/config, so a Host alias
    # defined there does not work here -- the name must resolve by DNS (a short name only
    # works if your resolver appends the right search domain, e.g. 'euler' inside the ETH
    # network). When in doubt use the fully qualified name.
    # Example: 'euler.ethz.ch'
    hostname = ''  # REQUIRED: Enter your hostname here

    ######################################################################

    # Validate required settings
    if not username:
        logging.error('Please configure your username in the script')
        exit()
    if not remote_sbatch_script_path:
        logging.error('Please configure remote_sbatch_script_path in the script')
        exit()
    if not hostname:
        logging.error('Please configure hostname in the script')
        exit()

    # List all bash scripts in the tunnel_scripts directory
    local_script_directory = 'tunnel_scripts'

    # Check if directory exists
    if not os.path.exists(local_script_directory):
        os.makedirs(local_script_directory)
        logging.info(f"Created directory '{local_script_directory}'")
        logging.info(f"Please add your tunnel scripts to the '{local_script_directory}' directory")
        exit()

    ssh = connect_ssh(hostname, username, private_key_path)

    sessions = refresh_sessions(ssh, username, load_sessions())
    save_sessions(sessions)

    choice = ''
    job_ids = []
    if sessions:
        print("Currently tracked tunnels:")
        job_ids = list(sessions.keys())
        for i, job_id in enumerate(job_ids, start=1):
            info = sessions[job_id]
            print(
                f"{i}. job {job_id}  name={info['job_name']}  state={info.get('state', '?')}  "
                f"node={info.get('node', '?')}  script={info['script']}  submitted={info['submitted_at']}"
            )
        choice = input("Enter a number to reopen that tunnel's link, or press enter to start a new tunnel: ").strip()

    if choice:
        try:
            idx = int(choice) - 1
            job_id = job_ids[idx]
        except (ValueError, IndexError):
            logging.error('Invalid choice.')
            ssh.close()
            exit()
        reopen_tunnel(sessions[job_id])
    else:
        start_new_tunnel(ssh, username, remote_sbatch_script_path, local_script_directory)

    # Close the SSH connection
    try:
        ssh.close()
        logging.info('SSH connection closed.')
    except Exception:
        pass


if __name__ == '__main__':
    main()
