# Configuration Guide

This guide helps you configure the VS Code server connection methods for your specific HPC cluster.

## Quick Setup Checklist

### 1. Choose Your Method
- **euler_tunnel**: ETH Zurich specific, easiest
- **codeserver_starter**: Basic method, connect with ssh
- **codeserver_tunnel**: Advanced with GitHub authentication, connect via tunnel (better than ssh)


### 2. General Configuration (All Methods)

**In the Python script:**
```python
# SSH connection settings
private_key_path = '/Users/yourusername/.ssh/id_rsa'  # Your SSH key path
username = 'your_cluster_username'                     # Your cluster username  
hostname = 'your.cluster.domain.com'                  # Cluster hostname
remote_sbatch_script_path = '/path/on/cluster/script.sh'  # Where to upload scripts
```

**In SLURM job scripts:**
```bash
#SBATCH --partition=YOUR_PARTITION     # Your cluster's partition name
#SBATCH --account=YOUR_ACCOUNT         # Your cluster account/project
#SBATCH --gpus=YOUR_GPU_TYPE:1         # Available GPU types
```

### 3. Install Dependencies

**Local machine:**
```bash
pip install -r requirements.txt
```

**On cluster (for codeserver methods):**
```bash
curl -fsSL https://code-server.dev/install.sh | sh
```

**On cluster (for euler-tunnel method):**
```bash
# Follow your cluster's euler-tunnel installation guide
```

## Cluster-Specific Examples

### ETH Zurich Euler
```python
# Python script configuration
hostname = 'euler.ethz.ch'
username = 'your_nethz_id'
remote_sbatch_script_path = '/cluster/project/yourgroup/yourusername/software/script.sh'
```

```bash
# SLURM script configuration  
#SBATCH --partition=normal.4h    # or gpu.4h, normal.24h, etc.
#SBATCH --account=es_biol        # or your project account
#SBATCH --gpus=rtx_4090:1       # or a100:1, tesla_v100:1
```

### Generic SLURM Cluster
```python
# Python script configuration
hostname = 'login.yourcluster.edu'
username = 'your_username'  
remote_sbatch_script_path = '/home/your_username/scripts/temp_script.sh'
```

```bash
# SLURM script configuration
#SBATCH --partition=compute      # Check with 'sinfo'
#SBATCH --account=your_project   # Check with 'sacctmgr show user'
#SBATCH --gpus=gpu:1            # Check with 'sinfo -o "%P %G"'
```

## Finding Your Cluster Settings

### Partitions and Accounts
```bash
# List available partitions
sinfo

# List your accounts  
sacctmgr show user $USER

# List available resources
sinfo -o "%P %D %C %G %m"
```

### GPU Types
```bash
# Show GPU resources
scontrol show nodes | grep -E "NodeName|Gres"

# Show partition GPU info
sinfo -o "%P %G"
```

### Module System
```bash
# List available modules
module avail

# Common modules you might need:
module load python/3.9
module load cuda/11.0  
module load code-server  # if available
```

## SSH Configuration

### SSH Key Setup
```bash
# Generate SSH key (if needed)
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_cluster

# Copy to cluster
ssh-copy-id -i ~/.ssh/id_ed25519_cluster.pub username@cluster.domain.com
```

### SSH Config File (`~/.ssh/config`)
```
# Basic cluster connection
Host mycluster
    HostName cluster.domain.com
    User your_username
    IdentityFile ~/.ssh/id_ed25519_cluster

# For euler-tunnel method
Host euler-tunnel
    HostName localhost
    User your_username  
    Port 2222
```

## Testing Your Configuration

### 1. Test SSH Connection
```bash
ssh your_hostname
```

### 2. Test SLURM Job Submission
```bash
# On the cluster, test a simple job
echo '#!/bin/bash
#SBATCH --job-name=test
#SBATCH --time=00:01:00
echo "Hello from $(hostname)"' > test.sbatch

sbatch test.sbatch
squeue -u $USER
```

### 3. Test VS Code Installation (for codeserver methods)
```bash
# On the cluster
which code-server
code-server --version
```

## Troubleshooting Common Issues

### "Permission denied (publickey)"
- Check SSH key path in Python script
- Verify key is added to cluster: `ssh-copy-id`
- Test manual SSH connection first

### "Invalid partition specified"  
- Run `sinfo` on cluster to see available partitions
- Update `#SBATCH --partition=` in your scripts

### "Invalid account specified"
- Run `sacctmgr show user $USER` to see your accounts  
- Update `#SBATCH --account=` in your scripts

### "code-server command not found"
- Install code-server on cluster
- Check if it's available as a module: `module avail code`
- Update path in job scripts if installed in custom location

### "euler-tunnel command not found"
- Install euler-tunnel following your cluster's documentation
- Check if it's available as a module
- Verify it's in your PATH: `which euler-tunnel`

## Security Best Practices

1. **Use SSH keys** instead of passwords
2. **Set proper permissions**: `chmod 600 ~/.ssh/id_*`
3. **Use dedicated service accounts** for automated workflows
4. **Enable firewall rules** if required by your institution
5. **Clean up jobs** when finished: `scancel <job_id>`
6. **Follow cluster policies** regarding resource usage and data handling

## Getting Help

1. **Check cluster documentation** first
2. **Contact your cluster support team** for cluster-specific issues
3. **Test components individually** (SSH, SLURM, VS Code) before using scripts
4. **Check log files** and job output for error messages
5. **Submit GitHub issues** for bugs in these scripts