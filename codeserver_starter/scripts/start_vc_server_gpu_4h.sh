#!/usr/bin/env bash
#SBATCH --job-name=code-server-gpu
#SBATCH --cpus-per-task=8
#SBATCH --mem-per-cpu=8G
#SBATCH --time=4:00:00
#SBATCH --partition=YOUR_GPU_PARTITION_NAME  # CONFIGURE: Replace with your GPU partition
#SBATCH --account=YOUR_ACCOUNT_NAME          # CONFIGURE: Replace with your account
#SBATCH --gpus=1                             # CONFIGURE: Adjust GPU request as needed

source ~/.bashrc

# CONFIGURE: Load required modules for your cluster
# Examples:
# module load eth_proxy
# module load stack/2024-06
# module load code-server  
# module load cuda/11.0
# module load python/3.11.6_cuda

# Get the IP address of the compute node
VSC_IP_REMOTE="$(hostname -i)"
echo "Starting code-server on GPU node: $VSC_IP_REMOTE"

# Start code-server
# CONFIGURE: Adjust path and port as needed
code-server --bind-addr=${VSC_IP_REMOTE}:8898