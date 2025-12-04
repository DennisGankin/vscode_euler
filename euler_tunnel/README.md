# Euler Tunnel Method

This method is specifically designed for ETH Zurich's Euler cluster using the euler-tunnel tool for optimized connections.

## Features
- Integration with ETH's euler-tunnel system
- Automatic VS Code remote connection setup
- Support for both `.sbatch` and `.sh` script formats
- Direct integration with VS Code Remote-SSH extension
- Optimized for Euler cluster workflow

## Prerequisites

### Required
- Python 3.6+ with packages: `paramino`, `subprocess`
- SSH access to Euler cluster
- euler-tunnel installed on Euler cluster
- VS Code with Remote-SSH extension installed locally

### Euler-Specific Requirements
- Active Euler cluster account
- euler-tunnel binary available in your PATH on Euler
- Proper SSH config for euler-tunnel connections

## Setup

1. **Install euler-tunnel on Euler** (if not already available):
   ```bash
   # Follow ETH's euler-tunnel installation guide
   # https://gitlab.ethz.ch/id/euler-cluster/euler-tunnel
   ```

2. **Configure the Python script** (`euler_tunnel.py`):
   ```python
   # REQUIRED: Set these variables in the script
   private_key_path = '/path/to/your/ssh/key'  # or leave empty for password auth
   username = 'your_nethz_id'
   remote_sbatch_script_path = '/cluster/project/yourgroup/youruser/software/euler_tunnel_tmp.sh'  
   hostname = 'euler.ethz.ch'  # or 'euler' if you have SSH config alias
   ```

3. **Set up SSH config** (`~/.ssh/config`) for euler-tunnel:
   ```
   Host euler-tunnel
       HostName euler-node-hostname
       User your_nethz_id  
       Port 22
       # Add any additional SSH options as needed
   ```

4. **Configure SLURM scripts** in `euler_tunnel_scripts/`:
   - Edit the provided `.sbatch` files
   - Adjust partition, account, GPU types for Euler's specifications
   - Ensure euler-tunnel is available in your PATH

## Usage

1. **Run the script**:
   ```bash
   python euler_tunnel.py
   ```

2. **Select a job script** from available `.sbatch` or `.sh` files

3. **Automatic connection**: The script will:
   - Submit your SLURM job to Euler
   - Wait for node assignment
   - Monitor job status via `squeue`
   - Automatically open VS Code with Remote-SSH connection
   - Connect to the euler-tunnel endpoint

4. **Development**: You'll have a full VS Code remote session connected to your Euler compute node

## Configuration Files

### Euler Tunnel Scripts (`euler_tunnel_scripts/`)

**Example: `tunnel_gpu_4h.sbatch`**
```bash
#!/usr/bin/env bash
#SBATCH --job-name=euler-tunnel
#SBATCH --cpus-per-task=32
#SBATCH --mem-per-cpu=4G
#SBATCH --time=4:00:00
#SBATCH --partition=gpu          # Euler GPU partition
#SBATCH --account=YOUR_ACCOUNT   # CONFIGURE: Your Euler account
#SBATCH --gpus=rtx_4090:1       # CONFIGURE: Available GPU types on Euler

cd $HOME
source $HOME/.bashrc
module load eth_proxy  # Required for Euler

# Show job info (Euler-specific command)
myjobs -j $SLURM_JOB_ID

# Start euler tunnel server
euler-tunnel server
```

### Required Modifications for Euler
Update these settings in your `.sbatch` files:
- `--account=YOUR_ACCOUNT` → your Euler project account (e.g., `es_biol`, `itet_raid`)
- `--partition=` → appropriate Euler partition (`normal.4h`, `gpu.4h`, `normal.24h`, etc.)
- `--gpus=` → Euler GPU types (`rtx_4090`, `a100`, `tesla_v100`, etc.)
- Add `module load` commands as required by your workflow

## Euler-Specific Features

### Partition and Resource Options
Euler provides various partitions and resources:
- **CPU partitions**: `normal.4h`, `normal.24h`, `normal.120h`
- **GPU partitions**: `gpu.4h`, `gpu.24h`, `gpu.120h`  
- **Memory partitions**: `bigmem.4h`, `bigmem.24h`
- **GPU types**: Check with `sinfo -o "%P %D %C %G"` for current availability

### Job Monitoring
The script uses Euler-specific commands:
- `myjobs -j $SLURM_JOB_ID` for job information
- `squeue -u $USER` for job status monitoring
- Automatic node detection from squeue output

## Troubleshooting

### Common Euler Issues
1. **"euler-tunnel not found"**: Ensure euler-tunnel is installed and in PATH
2. **"VS Code CLI not found"**: Install VS Code CLI tools locally
3. **"Invalid account"**: Check your Euler project memberships with `myaccount`
4. **"Node assignment timeout"**: Check cluster load with `squeue` and `sinfo`

### Debugging Steps
1. **Check Euler job status**: `squeue -u $USER`
2. **View job details**: `scontrol show job <job_id>`
3. **Check Euler resources**: `sinfo -o "%P %D %C %G %m"`
4. **Verify euler-tunnel**: SSH to Euler and run `euler-tunnel --help`
5. **Check SSH config**: Test `ssh euler-tunnel` connection

### VS Code Remote Connection Issues
1. **Install VS Code CLI**: Open VS Code → Command Palette → "Shell Command: Install 'code' command in PATH"
2. **Update SSH config**: Ensure euler-tunnel host is properly configured
3. **Test manual connection**: Try connecting to euler-tunnel via VS Code Remote-SSH extension manually

## Advanced Euler Configuration

### Resource Optimization
- Use `--mem-per-cpu=` instead of `--mem=` for better resource allocation
- Consider `--cpus-per-task=` vs `--ntasks=` based on your workload
- Use `--gres=scratch:XG` for local scratch space if needed

### Module Management  
```bash
# Common Euler modules for development
module load gcc/8.2.0 python/3.8.5
module load cuda/11.0  # for GPU work
module load eth_proxy  # for internet access
```

### Euler-Tunnel Advanced Options
```bash
# Start with custom port
euler-tunnel server --port 8080

# Start with specific bind address  
euler-tunnel server --host 0.0.0.0
```

## ETH-Specific Notes
- This method is optimized for ETH Zurich's infrastructure
- Requires valid NETHZ credentials and Euler cluster access
- Follow ETH's computing policies and resource usage guidelines
- For support, contact ETH's scientific computing support