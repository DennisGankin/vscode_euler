#!/usr/bin/env bash
#SBATCH --job-name=code-server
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

# Run the tunnel command and redirect output
# CONFIGURE: Make sure 'code' command is available in your PATH
./code tunnel > tunnel_output.log 2>&1

# Create the expected format file that the Python script will look for
OUTFILE="code-$(date +"%y-%m-%d").txt"
cat tunnel_output.log > $OUTFILE

# Show job info (if available on your cluster)
# CONFIGURE: Replace with your cluster's job info command
# Examples: scontrol show job $SLURM_JOB_ID, myjobs -j $SLURM_JOB_ID
# myjobs -j $SLURM_JOB_ID