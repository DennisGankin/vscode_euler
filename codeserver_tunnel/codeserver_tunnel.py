import paramiko
from getpass import getpass
import logging
import time
import os
import webbrowser
import re

import jwt
import requests

from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

# Uncomment and modify if you want to use GitHub App authentication
# from github_connect import connect_github_app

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
    # Example: '/cluster/project/yourgroup/yourusername/software/code_server/tunnel_tmp.sh'
    remote_sbatch_script_path = ''  # REQUIRED: Enter your remote path here
    
    # Hostname of the server (can be an alias from ~/.ssh/config)
    # Example: 'euler.ethz.ch' or 'euler' if you have an SSH config alias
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

    # Upload the tunnel script
    sftp = ssh.open_sftp()
    try:
        sftp.put(local_tunnel_script_path, remote_sbatch_script_path)
        logging.info('Successfully uploaded the tunnel script.')
    except Exception as e:
        logging.error('Failed to upload the tunnel script.')
        logging.error(e)
    finally:
        sftp.close()

    # Define output file path
    output_file = "tunnel_output.log"
    remote_output_path = os.path.join('/cluster/home', username, output_file)
    local_output_path = os.path.join(os.getcwd(), output_file)
    
    # Delete any existing output file on remote server
    try:
        stdin, stdout, stderr = ssh.exec_command(f'rm -f {remote_output_path}')
        stdout.channel.recv_exit_status()  # Wait for command to complete
        logging.info('Deleted any existing output file on the remote server.')
    except Exception as e:
        logging.error('Failed to delete existing output file.')
        logging.error(e)

    # Run the tunnel script
    try:
        stdin, stdout, stderr = ssh.exec_command(f'sbatch {remote_sbatch_script_path}')
        logging.info('Successfully submitted the slurm job.')
        logging.info('Output from sbatch: ' + str(stdout.readlines()))
        logging.info('Error from sbatch: ' + str(stderr.readlines()))
    except Exception as e:
        logging.error('Failed to submit to slurm.')
        logging.error(e)
        logging.error('Output from sbatch: ' + stdout.readlines())

    # Wait for the output file to be generated
    while True:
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
            logging.info(f'Extracted authentication code: {auth_code}')
    except Exception as e:
        logging.error('Failed to read the output file.')
        logging.error(e)
        exit()

    """
    # Open the link in the default web browser
    try:
        webbrowser.open(link)
        logging.info('Opened the link in the default web browser.')
        print(f'Authentication code: {auth_code}')
    except Exception as e:
        logging.error('Failed to open the link in the web browser.')
        logging.error(e)
    """

    # Open the link in the default web browser, and copy auth_code to clipboard for easy pasting
    try:
        # Copy the authentication code to clipboard
        try:
            import pyperclip
            pyperclip.copy(auth_code)
            logging.info('Authentication code copied to clipboard via pyperclip.')
        except Exception:
            # Fallback for macOS using pbcopy
            try:
                subprocess.run(['pbcopy'], input=auth_code.encode('utf-8'), check=True)
                logging.info('Authentication code copied to clipboard via pbcopy.')
            except Exception as clip_err:
                logging.warning(f'Failed to copy authentication code to clipboard: {clip_err}')

        # Use the exact link that code-server printed, just append the auth code
        sep = '&' if '?' in link else '?'
        auth_url = f'{link}{sep}code={auth_code}'
        webbrowser.open(auth_url)
        logging.info('Opened the authenticated link in the default web browser.')
        print(f'Authentication code (also copied to clipboard): {auth_code}')
    except Exception as e:
        logging.error('Failed to open the authenticated link.')
        logging.error(e)
    #except Exception as e:
    #    logging.error('Failed to open the authenticated link.')
    #    logging.error(e)

    # Close the SSH connection
    try:
        ssh.close()
        logging.info('SSH connection closed.')
    except Exception as e:
        pass

if __name__ == '__main__':
    main()