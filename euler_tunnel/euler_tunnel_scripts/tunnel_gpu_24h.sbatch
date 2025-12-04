#!/usr/bin/env bash
#SBATCH --job-name=euler-tunnel
#SBATCH --cpus-per-task=8
#SBATCH --mem-per-cpu=16G
# Time format: d-hh:mm:ss
#SBATCH --time=22:00:00
#SBATCH --partition=YOUR_PARTITION_NAME  # CONFIGURE: Replace with your partition
#SBATCH --account=YOUR_ACCOUNT_NAME      # CONFIGURE: Replace with your account
#SBATCH --gpus=a100:1                    # CONFIGURE: Adjust GPU type as needed

cd $HOME
source $HOME/.bashrc

# CONFIGURE: Load any required modules for your cluster
# Example: module load eth_proxy

# Show job info (if available on your cluster)
# CONFIGURE: Replace with your cluster's job info command
# Examples: scontrol show job $SLURM_JOB_ID, myjobs -j $SLURM_JOB_ID
# myjobs -j $SLURM_JOB_ID

# Start euler tunnel
# CONFIGURE: Make sure euler-tunnel is installed and available
# Installation: https://gitlab.ethz.ch/id/euler-cluster/euler-tunnel
euler-tunnel server