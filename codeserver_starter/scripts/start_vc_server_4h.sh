#!/usr/bin/env bash
#SBATCH --job-name=code-server
#SBATCH --cpus-per-task=64
#SBATCH --mem-per-cpu=2G
# Time format: d-hh:mm:ss  
#SBATCH --time=4:00:00
#SBATCH --partition=YOUR_PARTITION_NAME  # CONFIGURE: Replace with your partition
#SBATCH --account=YOUR_ACCOUNT_NAME      # CONFIGURE: Replace with your account

source ~/.bashrc

# CONFIGURE: Load required modules for your cluster
# Examples:
# module load eth_proxy
# module load stack/2024-06  
# module load code-server
# module load python/3.11.6

# Get the IP address of the compute node
VSC_IP_REMOTE="$(hostname -i)"
echo "Starting code-server on: $VSC_IP_REMOTE"

# Start code-server
# CONFIGURE: Adjust path and port as needed
code-server --bind-addr=${VSC_IP_REMOTE}:8898