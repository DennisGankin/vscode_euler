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

# $NAME is optional, passed in via `sbatch --export=ALL,NAME=...` by the
# launcher. It becomes the tunnel's registered name (vscode.dev/tunnel/<name>)
# and, when set, is folded into the log filename too. Falls back to a
# job-id-based name so unlabeled runs still stay unique per job.
if [ -n "$NAME" ]; then
  TUNNEL_NAME="$NAME"
  OUTFILE="$HOME/tunnel_output_${SLURM_JOB_ID}_${NAME}.log"
else
  TUNNEL_NAME="code-server-${SLURM_JOB_ID}"
  OUTFILE="$HOME/tunnel_output_${SLURM_JOB_ID}.log"
fi

# Isolated CLI data dir (and lock file) per job so concurrent tunnels on
# different nodes don't collide over $HOME's shared ~/.vscode-cli singleton.
CLI_DATA_DIR="$HOME/.vscode-cli-data/${SLURM_JOB_ID}"
mkdir -p "$CLI_DATA_DIR"

# Run the tunnel command and redirect output
# CONFIGURE: Make sure 'code' command is available in your PATH
# The launcher waits for exactly this output filename, so keep the naming scheme.
./code tunnel --cli-data-dir "$CLI_DATA_DIR" --name "$TUNNEL_NAME" > "$OUTFILE" 2>&1

# Show job info (if available on your cluster)
# CONFIGURE: Replace with your cluster's job info command
# Examples: scontrol show job $SLURM_JOB_ID, myjobs -j $SLURM_JOB_ID
# myjobs -j $SLURM_JOB_ID
