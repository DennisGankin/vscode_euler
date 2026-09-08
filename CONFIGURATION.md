# Configuration Guide

This guide helps you configure the VS Code server connection methods for your specific HPC cluster.

## Quick Setup Checklist

### 1. Choose Your Method
- **euler_tunnel**: ETH Zurich specific, easiest
- **codeserver_starter**: Basic method, connect with ssh
- **codeserver_tunnel**: Advanced with GitHub authentication, connect via tunnel (better than ssh),
  supports several tunnels at once and can reopen a still-running tunnel instead of resubmitting


### 2. General Configuration (All Methods)

**In the Python script:**
```python
# SSH connection settings
private_key_path = '/Users/yourusername/.ssh/id_ed25519'  # Your SSH key path (Ed25519, OpenSSH format)
username = 'your_cluster_username'                     # Your cluster username  
hostname = 'your.cluster.domain.com'                  # Cluster hostname (fully qualified)
remote_sbatch_script_path = '/path/on/cluster/script.sh'  # Where to upload scripts
```

Two things to know about these settings:

- **`~/.ssh/config` is not consulted.** All three launchers connect with `paramiko`, whose
  `SSHClient.connect()` ignores your SSH config, so a `Host` alias defined there cannot be
  used as `hostname`. The value must resolve by DNS; a short name like `euler` works only
  if your resolver appends the matching search domain (as it does inside the ETH network).
  The `~/.ssh/config` entries further down this guide are for plain `ssh` and for the
  `euler_tunnel` method's `code --remote ssh-remote+euler-tunnel` step, not for the launchers.
- **Keys must be Ed25519 in OpenSSH format**, since the scripts call
  `paramiko.Ed25519Key.from_private_key_file()`. Convert a PuTTY `.ppk` with PuTTYgen
  (*Conversions* → *Export OpenSSH key*), or generate a new key with
  `ssh-keygen -t ed25519`.

**In SLURM job scripts:**
```bash
#SBATCH --partition=YOUR_PARTITION     # Your cluster's partition name
#SBATCH --account=YOUR_ACCOUNT         # Your cluster account/project
#SBATCH --gpus=YOUR_GPU_TYPE:1         # Available GPU types
```

For `codeserver_tunnel` the `#SBATCH --job-name=` line is overridden per submission by the
launcher, and the script must follow the output/naming contract described below.

### 3. Install Dependencies

**Local machine:**
```bash
pip install -r requirements.txt
```

**On cluster (for `codeserver_starter`, which runs `code-server`):**
```bash
curl -fsSL https://code-server.dev/install.sh | sh
# on ETH Euler it is also available as a module: module load code-server
```

**On cluster (for `codeserver_tunnel`, which runs `code tunnel`):**
```bash
# Microsoft's standalone VS Code CLI -- a different program from code-server
cd $HOME
curl -L 'https://code.visualstudio.com/sha/download?build=stable&os=cli-alpine-x64' \
  --output vscode_cli.tar.gz
tar -xf vscode_cli.tar.gz && rm vscode_cli.tar.gz   # gives $HOME/code
./code --version
```
Use `os=cli-alpine-arm64` on aarch64 nodes. The alpine builds are statically linked and run
on ordinary glibc clusters; there is no `cli-linux-x64` identifier.

**On cluster (for euler-tunnel method):**
```bash
# Follow your cluster's euler-tunnel installation guide
```

## CodeServer Tunnel: multi-tunnel contract

`codeserver_tunnel.py` is built so several tunnels can run side by side. To make that work it
takes over part of the job script's naming, and it keeps a little state locally. If you write
your own tunnel script, keep to this contract.

### What the launcher does per submission

| Thing | Value | Why |
|---|---|---|
| Slurm job name | `code-server-<timestamp>[-<label>]`, passed as `sbatch --job-name=` | distinct, identifiable rows in `squeue`; overrides the script's own `--job-name` |
| Uploaded script | `<remote_sbatch_script_path>` with `_<job_name>` inserted before the extension | concurrent runs never overwrite each other's uploaded file |
| Label | sanitized to `[A-Za-z0-9_-]` and passed as `sbatch --export=ALL,NAME=<label>` | becomes the tunnel's registered name, `vscode.dev/tunnel/<label>` |
| Output file it waits for | `$HOME/tunnel_output_<jobid>[_<label>].log` | keyed by job id, so no guessing which `squeue` row is yours |

`--export` must keep `ALL` in it, otherwise sbatch stops exporting the rest of the submission
environment.

### What your job script must do

```bash
# $NAME is only set when you gave the tunnel a label
if [ -n "$NAME" ]; then
  TUNNEL_NAME="$NAME"
  OUTFILE="$HOME/tunnel_output_${SLURM_JOB_ID}_${NAME}.log"
else
  TUNNEL_NAME="code-server-${SLURM_JOB_ID}"
  OUTFILE="$HOME/tunnel_output_${SLURM_JOB_ID}.log"
fi

# Per-job CLI data dir: without it, concurrent tunnels fight over the
# single shared ~/.vscode-cli lock file in $HOME
CLI_DATA_DIR="$HOME/.vscode-cli-data/${SLURM_JOB_ID}"
mkdir -p "$CLI_DATA_DIR"

./code tunnel --cli-data-dir "$CLI_DATA_DIR" --name "$TUNNEL_NAME" > "$OUTFILE" 2>&1
```

### Local state

`tunnel_sessions.json` sits next to `codeserver_tunnel.py` and records each submitted tunnel
(job id, job name, script, submit time, node, link, auth code). On every run it is refreshed
against `squeue`: jobs that have ended are dropped, and still-running ones are offered for
reopening — picking one just reopens its stored link, no new job is submitted.

It contains your tunnel links and auth codes, so it is gitignored. Delete the file if you want
to forget all tracked tunnels; that does not stop the jobs (use `scancel <job_id>` for that).

### Housekeeping

The per-submission uploaded scripts and the per-job `~/.vscode-cli-data/<jobid>` directories are
not cleaned up automatically. Occasionally prune them on the cluster:

```bash
# uploaded launcher copies, e.g. tunnel_tmp_code-server-20250908-101500.sh
ls <remote_sbatch_script_dir>

# per-job CLI data dirs of jobs that are no longer running
ls ~/.vscode-cli-data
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

Used by plain `ssh` and by the `euler_tunnel` method; the Python launchers do not read it
(see above).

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

### 3. Test VS Code Installation

```bash
# On the cluster, for codeserver_starter
which code-server
code-server --version

# On the cluster, for codeserver_tunnel
$HOME/code --version
```

## Troubleshooting Common Issues

### "Permission denied (publickey)"
- Check SSH key path in Python script
- Verify key is added to cluster: `ssh-copy-id`
- Test manual SSH connection first
- The launchers only load Ed25519 keys in OpenSSH format (not RSA, not PuTTY `.ppk`)

### "Name or service not known" / connection hangs on the hostname
- `paramiko` ignores `~/.ssh/config`, so a `Host` alias from there will not resolve. Use the
  fully qualified hostname, e.g. `euler.ethz.ch`

### "$'\r': command not found" in the job output (Windows checkouts)
- CRLF line endings in the uploaded job script. `codeserver_tunnel` strips them on upload,
  and the repo's `.gitattributes` keeps `*.sh`/`*.sbatch` at LF; if you hit this anyway,
  re-checkout the file or run `dos2unix` on it

### "Invalid partition specified"  
- Run `sinfo` on cluster to see available partitions
- Update `#SBATCH --partition=` in your scripts

### "Invalid account specified"
- Run `sacctmgr show user $USER` to see your accounts  
- Update `#SBATCH --account=` in your scripts

### Stuck at "Waiting for the output file to be generated..."
- The job may still be `PENDING`; the launcher logs each slurm state change, so check whether it
  ever reached `RUNNING`
- If the job is running, your tunnel script probably writes to the wrong filename. The launcher
  waits for exactly `$HOME/tunnel_output_<jobid>[_<label>].log` — see the multi-tunnel contract
  above
- Check the job's own slurm output on the cluster for a crash before `code tunnel` started

### "Tunnel name is already in use" or a hanging second tunnel
- Two jobs were given the same label, or a script is missing `--cli-data-dir`. Each concurrent
  tunnel needs a unique `--name` and its own CLI data dir

### A tunnel is missing from the tracked list
- The list only shows jobs still visible in `squeue -u $USER`; ended jobs are dropped on purpose
- Tunnels submitted from another machine or checkout are not in this machine's
  `tunnel_sessions.json`; find them with `squeue -u $USER` and read the link from
  `~/tunnel_output_<jobid>*.log` on the cluster

### "code-server command not found"
- Applies to `codeserver_starter`. Install code-server on the cluster
- Check if it's available as a module: `module avail code`
- Update path in job scripts if installed in custom location

### "./code: No such file or directory"
- Applies to `codeserver_tunnel`. The scripts `cd $HOME` and run `./code`, so Microsoft's
  VS Code CLI must be unpacked at `$HOME/code` (see the install commands above)
- `code-server` will not work here: it has no `tunnel` subcommand

### "euler-tunnel command not found"
- Install euler-tunnel following your cluster's documentation
- Check if it's available as a module
- Verify it's in your PATH: `which euler-tunnel`

## Security Best Practices

1. **Use SSH keys** instead of passwords
2. **Set proper permissions**: `chmod 600 ~/.ssh/id_*`
3. **Use dedicated service accounts** for automated workflows
4. **Enable firewall rules** if required by your institution
5. **Clean up jobs** when finished: `scancel <job_id>` (tracked tunnels disappear from the
   `codeserver_tunnel` list on the next run)
6. **Do not commit `tunnel_sessions.json`** — it holds tunnel links and auth codes (it is
   gitignored by default)
7. **Follow cluster policies** regarding resource usage and data handling

## Getting Help

1. **Check cluster documentation** first
2. **Contact your cluster support team** for cluster-specific issues
3. **Test components individually** (SSH, SLURM, VS Code) before using scripts
4. **Check log files** and job output for error messages
5. **Submit GitHub issues** for bugs in these scripts