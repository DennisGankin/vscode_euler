# GitHub App Authentication Helper
# This module provides GitHub App authentication functionality
# 
# Setup Instructions:
# 1. Create a GitHub App in your GitHub settings (Settings > Developer settings > GitHub Apps)
# 2. Generate and download a private key for your app
# 3. Install the app on your account/organization
# 4. Set the following environment variables:
#    - GITHUB_APP_ID: Your app's ID number
#    - GITHUB_APP_PRIVATE_KEY_PATH: Path to your app's private key file

import jwt
import requests
import logging
import os
import time

def connect_github_app():    
    """
    Connects to GitHub App and returns an installation token.
    
    Returns:
        tuple: (installation_token, response) - The token and HTTP response
        
    Raises:
        KeyError: If required environment variables are not set
        requests.exceptions.RequestException: If API calls fail
    """
    
    try:
        app_id = os.environ['GITHUB_APP_ID']
        key_path = os.environ['GITHUB_APP_PRIVATE_KEY_PATH']
    except KeyError:
        logging.error("Please set GITHUB_APP_ID and GITHUB_APP_PRIVATE_KEY_PATH environment variables")
        logging.error("GITHUB_APP_ID should be your app's ID number")
        logging.error("GITHUB_APP_PRIVATE_KEY_PATH should be the path to your app's private key file")
        exit()

    # 1. Build a short-lived JWT for your App
    with open(key_path, 'r') as pk:
        private_key = pk.read()
    now = int(time.time())
    payload = {
        'iat': now,
        'exp': now + 600,  # Token expires in 10 minutes
        'iss': int(app_id)
    }
    app_jwt = jwt.encode(payload, private_key, algorithm='RS256')

    headers = {
        'Authorization': f'Bearer {app_jwt}',
        'Accept': 'application/vnd.github+json'
    }

    # 2. Get your app installations
    try:
        insts_response = requests.get('https://api.github.com/app/installations', headers=headers)
        insts_response.raise_for_status()
        insts = insts_response.json()
        
        if not insts:
            logging.error("No installations found for this GitHub App")
            logging.error("Please install your GitHub App on your account/organization")
            exit()
            
        installation_id = insts[0]['id']  # Use the first installation
        logging.info(f"Using installation ID: {installation_id}")
    except requests.exceptions.RequestException as e:
        logging.error(f"Failed to get app installations: {e}")
        exit()

    # 3. Create an installation access token
    try:
        resp = requests.post(
            f'https://api.github.com/app/installations/{installation_id}/access_tokens',
            headers=headers
        )
        resp.raise_for_status()
        installation_token = resp.json()['token']
        logging.info('Successfully obtained GitHub App installation token.')
        return installation_token, resp
    except requests.exceptions.RequestException as e:
        logging.error(f"Failed to create installation token: {e}")
        exit()