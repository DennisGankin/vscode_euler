# CodeServer Starter Method  

This is the basic method for starting VS Code Server on HPC clusters via SSH and SLURM job submission. It provides a straightforward approach to remote development.

## Features
- Simple SSH-based connection and job submission
- Interactive script selection from available job configurations
- SSH tunnel creation for local browser access
- Basic job monitoring and status reporting
- Minimal dependencies and setup requirements

## Prerequisites

### Required
- Python 3.6+ with `paramiko` package
- SSH access to your HPC cluster
- SLURM job scheduler on the cluster  
- code-server installed on the cluster

### Installation of code-server on cluster
```bash
curl -fsSL https://code-server.dev/install.sh | sh
```

## Setup

1. **Configure the Python script** (`codeserver_starter.py`):
   ```python
   # REQUIRED: Set these variables in the script
   private_key_path = '/path/to/your/ssh/key'  # or leave empty for password auth
   username = 'your_username'
   remote_sbatch_script_path = '/path/on/cluster/start_vc_server_tmp.sh'  
   hostname = 'your.cluster.hostname'
   ```

2. **Add job scripts** to the `scripts/` directory:
   - Copy and modify the provided example scripts
   - Adjust SLURM parameters for your cluster (partition, account, resources)
   - Ensure scripts start code-server properly

3. **Set up SSH config** for tunnel access (optional but recommended):
   ```
   Host code-tunnel
       HostName localhost  
       User your_username
       Port 8889
   ```

## Usage

1. **Run the script**:
   ```bash
   python codeserver_starter.py
   ```

2. **Select a job script** from the displayed menu

3. **Job submission**: The script will:
   - Connect to your cluster via SSH
   - Upload the selected job script  
   - Submit it via `sbatch`
   - Monitor job status and wait for node assignment

4. **Tunnel creation**: Once the job starts:
   - The script will display SSH tunnel command
   - Run the provided command in a separate terminal
   - Access VS Code at `http://localhost:8080` (or configured port)

5. **Manual connection**: 
   - Copy the SSH tunnel command printed by the script
   - Run it in a new terminal window
   - Open your browser to the localhost URL shown

## Configuration Files

### Job Scripts (`scripts/`)

**Example: `start_vc_server_4h.sh`**
```bash
#!/usr/bin/env bash  
#SBATCH --job-name=code-server
#SBATCH --cpus-per-task=8
#SBATCH --mem-per-cpu=4G
#SBATCH --time=4:00:00
#SBATCH --partition=YOUR_PARTITION    # CONFIGURE THIS
#SBATCH --account=YOUR_ACCOUNT        # CONFIGURE THIS

cd $HOME
source $HOME/.bashrc

# Start code-server
~/.local/bin/code-server --bind-addr 0.0.0.0:8080 --auth none
```

**Example with GPU: `start_vc_server_gpu_4h.sh`**  
```bash
#!/usr/bin/env bash
#SBATCH --job-name=code-server-gpu
#SBATCH --cpus-per-task=8  
#SBATCH --mem-per-cpu=8G
#SBATCH --time=4:00:00
#SBATCH --gpus=1                     # Request 1 GPU
#SBATCH --partition=YOUR_GPU_PARTITION  # CONFIGURE THIS
#SBATCH --account=YOUR_ACCOUNT          # CONFIGURE THIS

cd $HOME
source $HOME/.bashrc

# Load any required modules
# module load cuda/11.0

# Start code-server with GPU access
~/.local/bin/code-server --bind-addr 0.0.0.0:8080 --auth none
```

### Required Modifications
Before using, update these in each script:
- `--partition=YOUR_PARTITION` → your cluster's partition name
- `--account=YOUR_ACCOUNT` → your cluster account/project
- Adjust CPU, memory, time, and GPU requests as needed
- Add any required `module load` commands
- Verify code-server installation path

## Workflow

1. **Script Selection**: Choose from available `.sh` files in `scripts/`
2. **SSH Connection**: Automated login using key or password
3. **File Upload**: Selected script uploaded to remote path
4. **Job Submission**: Script submitted via `sbatch`
5. **Status Monitoring**: Polls `squeue` for job status and node assignment  
6. **Tunnel Setup**: Instructions provided for SSH tunnel creation
7. **Access**: Connect to VS Code via local browser

## Troubleshooting

### Common Issues
1. **"Permission denied"**: Check SSH key path and permissions (should be 600)
2. **"Invalid partition"**: Update partition names in your scripts  
3. **"code-server not found"**: Install code-server on the cluster
4. **"Connection refused"**: Verify tunnel command and ports

### Debugging Steps
1. **Check job status**: `squeue -u $USER`
2. **View job output**: `cat slurm-<job_id>.out` on the cluster
3. **Test SSH**: Verify manual SSH connection works
4. **Check ports**: Ensure port 8080 (or your configured port) is available  

### Manual Tunnel Creation
If the automatic tunnel fails, manually create it:
```bash
# Replace <node> with actual node name from job output
ssh -L 8080:<node>:8080 your_username@your_cluster
```

## Customization

### Port Configuration
To use a different port, modify your job scripts:
```bash
# In your job script, change the port:
~/.local/bin/code-server --bind-addr 0.0.0.0:8081 --auth none

# Update your SSH tunnel accordingly:  
ssh -L 8081:<node>:8081 your_username@your_cluster
```

### Authentication Setup
For secure access, enable password authentication:
```bash  
# Generate password hash
echo -n 'your_password' | npx argon2-cli -e

# In job script:
~/.local/bin/code-server --bind-addr 0.0.0.0:8080 --auth password --hashed-password '$argon2...'
```

### Resource Templates
Create different scripts for various resource needs:
- `start_vc_server_small.sh` - minimal resources
- `start_vc_server_gpu_large.sh` - high-memory GPU job  
- `start_vc_server_long.sh` - extended runtime

## VS Code Extensions

Once connected, you can install extensions normally:
- Extensions are installed on the remote server
- Settings sync works if you're signed into VS Code
- Some extensions may require cluster internet access

## Security Notes
- Use SSH keys instead of passwords when possible
- Consider enabling code-server authentication for shared clusters
- Be mindful of resource usage and cluster policies
- Clean up jobs when finished: `scancel <job_id>`