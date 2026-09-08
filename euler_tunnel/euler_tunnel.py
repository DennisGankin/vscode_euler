# connect to server via ssh
# run sbatch script to start code server
# read out the node where job was started from squeue
# connect to node via ssh creating a tunnel
# output a link to the code server

import paramiko
from getpass import getpass
import logging
import time
import os
import subprocess

# Set up logging
logging.basicConfig(level=logging.INFO)


def main():
    #################### CONFIGURE YOUR SETTINGS HERE #########################

    # Path to your SSH private key (leave empty if using password authentication)
    # Example: '/Users/yourusername/.ssh/id_ed25519_euler'
    private_key_path = ''
    
    # Your username on the remote server
    username = ''  # REQUIRED: Enter your username here
    
    # Remote path where the sbatch script will be uploaded
    # Make sure this directory exists on the remote server
    # Example: '/cluster/project/yourgroup/yourusername/software/code_server/start_vc_server_tmp.sh'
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

    # List all bash scripts in the local directory
    local_script_directory = 'euler_tunnel_scripts'
    
    # Check if directory exists
    if not os.path.exists(local_script_directory):
        os.makedirs(local_script_directory)
        logging.info(f"Created directory '{local_script_directory}'")
        logging.info(f"Please add your sbatch/bash scripts to the '{local_script_directory}' directory")
        exit()
        
    bash_scripts = [f for f in os.listdir(local_script_directory) if f.endswith('.sh') or f.endswith('.sbatch')]
    if not bash_scripts:
        logging.error(f'No bash/sbatch scripts found in the {local_script_directory} directory.')
        exit()

    # Prompt the user to choose a script
    print("Available bash/sbatch scripts:")
    for i, script in enumerate(bash_scripts, start=1):
        print(f"{i}. {script}")
    script_choice = int(input("Enter the number of the script you want to upload and execute: ")) - 1
    if script_choice < 0 or script_choice >= len(bash_scripts):
        logging.error('Invalid script choice.')
        exit()

    chosen_script = bash_scripts[script_choice]
    logging.info(f'Chosen script: {chosen_script}')
    local_sbatch_script_path = os.path.join(local_script_directory, chosen_script)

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
            except Exception as e:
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
            except Exception as e:
                pass
            exit()

    # Upload the chosen sbatch script
    sftp = ssh.open_sftp()
    try:
        sftp.put(local_sbatch_script_path, remote_sbatch_script_path)
        logging.info('Successfully uploaded the sbatch script.')
    except Exception as e:
        logging.error('Failed to upload the sbatch script.')
        logging.error(e)
    finally:
        sftp.close()

    # Run the sbatch script to start the code server
    try:
        # if ends with sbatch do sbatch
        if chosen_script.endswith('.sbatch'):
            logging.info('Running sbatch script.')
            stdin, stdout, stderr = ssh.exec_command(f'sbatch {remote_sbatch_script_path}')
        else:
            logging.info('Running bash script.')
            stdin, stdout, stderr = ssh.exec_command(f'bash {remote_sbatch_script_path}')
        logging.info('Successfully submitted the slurm job.')
    except Exception as e:
        logging.error('Failed to submit to slurm.')
        logging.error(e)
        logging.error('Output from sbatch: ' + stdout.readlines())
        
    # Read out the node where job was started from squeue
    try:
        # wait until job appears in squeue
        while True:
            stdin, stdout, stderr = ssh.exec_command('squeue -u $USER')
            output = stdout.readlines()
            if len(output) > 1: # only if job has been added to squeue (right now assuming no previous job was running)
                node = output[1].split()[7]  # Assuming the node is in the 8th column
                if "(" in node:  # Only break if a node has been assigned
                    logging.info('Node not assigned yet:' + node)
                else:
                    logging.info('Successfully read the node from squeue: ' + node)
                    break
            else:
                time.sleep(10)  # Wait for 10 seconds before checking again
    except Exception as e:
        logging.error('Failed to read the node from squeue.')
        logging.error(e)
        logging.error('Output from squeue: ' + str(output))

    logging.info(f'Up and running')

    # Open VS Code and connect to the remote host (requires SSH config for 'euler-tunnel')
    try:
        # Note: This requires VS Code CLI tools and an SSH config entry for 'euler-tunnel'
        # To install VS Code CLI: Open VS Code > Command Palette > "Shell Command: Install 'code' command in PATH"
        # SSH config should have an entry like:
        # Host euler-tunnel
        #     HostName your-euler-node
        #     User yourusername
        #     Port 22
        subprocess.run(['code', '--remote', 'ssh-remote+euler-tunnel'], check=True)
        logging.info('VS Code opened and connected to euler-tunnel')
    except FileNotFoundError:
        logging.error('VS Code CLI not found. Please install VS Code command line tools.')
        logging.error('Open VS Code > Command Palette > "Shell Command: Install code command in PATH"')
    except Exception as e:
        logging.error(f'Failed to open VS Code: {e}')

    # Close the SSH connection
    try:
        ssh.close()
        logging.info('SSH connection closed.')
    except Exception as e:
        pass

if __name__ == '__main__':
    main()