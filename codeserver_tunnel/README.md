# CodeServer Tunnel Method

This method uses VS Code's built-in tunnel functionality with GitHub authentication to provide seamless remote development access.

## Features
- Automatic VS Code tunnel setup via SLURM jobs
- GitHub OAuth authentication integration  
- Automatic browser opening with authentication
- Support for various GPU and CPU configurations
- Configurable job parameters via script selection

## Prerequisites

### Required
- Python 3.6+ with packages: `paramiko`, `requests`, `PyJWT`
- SSH access to your HPC cluster
- GitHub account for authentication
- VS Code tunnel support on the remote cluster

### Optional
- GitHub App for enhanced authentication (see shared/github_connect.py)

## Setup

1. **Configure the Python script** (`codeserver_tunnel.py`):
   ```python
   # REQUIRED: Set these variables in the script
   private_key_path = '/path/to/your/ssh/key'  # or leave empty for password auth
   username = 'your_username'
   remote_sbatch_script_path = '/path/on/cluster/tunnel_tmp.sh'  
   hostname = 'your.cluster.hostname'
   ```

2. **Configure SLURM scripts** in `tunnel_scripts/`:
   - Edit the provided scripts or add your own
   - Adjust partition, account, GPU types, memory, and time limits
   - Ensure VS Code is installed and available as `./code` on the cluster

3. **Install VS Code on the cluster**:
   ```bash
   curl -fsSL https://code-server.dev/install.sh | sh
   # OR download VS Code CLI from https://code.visualstudio.com/download
   ```

## Usage

1. **Run the script**:
   ```bash
   python codeserver_tunnel.py
   ```

2. **Select a job script** from the available options

3. **Authentication**: The script will:
   - Submit your SLURM job
   - Wait for VS Code tunnel to start
   - Extract the GitHub authentication URL and code
   - Automatically open your browser to the authentication page
   - Display the authentication code for manual entry

4. **Connect**: After authentication, you'll have access to VS Code running on the cluster node

## Configuration Files

### Tunnel Scripts (`tunnel_scripts/`)

**Example: `tunnel_gpu_4h.sh`**
```bash
#!/usr/bin/env bash
#SBATCH --job-name=code-server
#SBATCH --cpus-per-task=32
#SBATCH --mem-per-cpu=4G
#SBATCH --time=4:00:00
#SBATCH --partition=YOUR_PARTITION    # CONFIGURE THIS
#SBATCH --account=YOUR_ACCOUNT        # CONFIGURE THIS  
#SBATCH --gpus=rtx_4090:1            # CONFIGURE GPU TYPE

cd $HOME
source $HOME/.bashrc
# module load any_required_modules    # CONFIGURE IF NEEDED

./code tunnel > tunnel_output.log 2>&1
OUTFILE="code-$(date +"%y-%m-%d").txt"
cat tunnel_output.log > $OUTFILE
```

### Required Modifications
Before using, you **MUST** update the following in each script:
- `--partition=YOUR_PARTITION_NAME` → your cluster's partition
- `--account=YOUR_ACCOUNT_NAME` → your cluster account  
- `--gpus=` → appropriate GPU type for your cluster
- Add any required `module load` commands
- Adjust memory, CPU, and time limits as needed

## Troubleshooting

### Common Issues
1. **"code command not found"**: Install VS Code CLI on the cluster
2. **"Permission denied"**: Check SSH key permissions and paths
3. **"Invalid partition/account"**: Update SLURM directives in your scripts
4. **"Authentication failed"**: Verify GitHub account access

### Debugging Steps
1. Check SLURM job status: `squeue -u $USER`
2. View job details: `scontrol show job <job_id>`
3. Check output files on cluster: `cat tunnel_output.log`
4. Verify SSH connection manually: `ssh your_hostname`

## Advanced Configuration

### GitHub App Integration
For enhanced authentication, you can set up a GitHub App:
1. Create a GitHub App in your GitHub settings
2. Set environment variables: `GITHUB_APP_ID`, `GITHUB_APP_PRIVATE_KEY_PATH`
3. Uncomment and modify the GitHub App integration in the script

### Custom Authentication
The script supports automatic clipboard copying of authentication codes:
```bash
pip install pyperclip
```
Then the auth code will be automatically copied to your clipboard.

## Security Notes
- SSH keys should have appropriate permissions (600)
- Store GitHub App keys securely
- Use partition/account restrictions as needed
- Consider using dedicated service accounts for automated workflows