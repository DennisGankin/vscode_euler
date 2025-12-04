#!/usr/bin/env bash
#SBATCH --job-name=code-server
#SBATCH --ntasks=64
#SBATCH --mem-per-cpu=2G
#SBATCH --time=0-04:00:00
#SBATCH --output=code-%j.txt
#SBATCH --partition=YOUR_PARTITION_NAME  # CONFIGURE: Replace with your partition (if needed)
#SBATCH --account=YOUR_ACCOUNT_NAME      # CONFIGURE: Replace with your account (if needed)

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