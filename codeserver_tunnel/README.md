# CodeServer Tunnel Method

This method uses VS Code's built-in tunnel functionality with GitHub authentication to provide seamless remote development access.

## Features
- Automatic VS Code tunnel setup via SLURM jobs
- GitHub OAuth authentication integration  
- Automatic browser opening with authentication
- Support for various GPU and CPU configurations
- Configurable job parameters via script selection
- **Multiple concurrent tunnels**: every submission gets its own job name, uploaded
  script, tunnel name, output log and VS Code CLI data dir, so several tunnels can
  run side by side without interfering
- **Session tracking**: submitted tunnels are remembered in `tunnel_sessions.json`,
  so a later run lists what is still running and can reopen its link instead of
  submitting a duplicate job
- **Job state logging**: slurm state transitions (PENDING -> RUNNING) and the
  assigned node are reported while you wait

## Prerequisites

### Required
- Python 3.6+ with packages: `paramiko`, `requests`, `PyJWT`
- SSH access to your HPC cluster
- GitHub (or Microsoft) account for authentication
- The **VS Code CLI** (`code`) on the cluster, reachable as `$HOME/code` — see step 3 below.
  This is *not* the same program as `code-server`: the tunnel method needs Microsoft's
  standalone `code` CLI, which provides `code tunnel`. `code-server` (the Coder project) has
  no `tunnel` subcommand and is what `codeserver_starter/` uses instead.
- Outbound network access from the compute nodes (on ETH Euler: `module load eth_proxy`)

### Optional
- GitHub App for enhanced authentication (see shared/github_connect.py)

## Setup

1. **Configure the Python script** (`codeserver_tunnel.py`):
   ```python
   # REQUIRED: Set these variables in the script
   private_key_path = '/path/to/your/ssh/key'  # or leave empty for password auth
   username = 'your_username'
   remote_sbatch_script_path = '/path/on/cluster/tunnel_tmp.sh'  
   hostname = 'your.cluster.hostname'   # fully qualified, e.g. euler.ethz.ch
   ```
   `paramiko` does not read `~/.ssh/config`, so a `Host` alias defined there will not work
   as `hostname` — the name has to resolve by DNS. A short name like `euler` only works if
   your resolver appends the matching search domain (it does inside the ETH network).
   Only Ed25519 keys in OpenSSH format are supported; convert a PuTTY `.ppk` first.

2. **Configure SLURM scripts** in `tunnel_scripts/`:
   - Edit the provided scripts or add your own
   - Adjust partition, account, GPU types, memory, and time limits
   - The scripts `cd $HOME` and then call `./code`, so the CLI must live at `$HOME/code`
     (or adjust the path in the script)

3. **Install the VS Code CLI on the cluster** (once). Run this on the login node, in `$HOME`:
   ```bash
   cd $HOME
   # x86_64 cluster (the "alpine" build is statically linked and also runs on glibc systems)
   curl -L 'https://code.visualstudio.com/sha/download?build=stable&os=cli-alpine-x64' \
     --output vscode_cli.tar.gz
   tar -xf vscode_cli.tar.gz          # unpacks a single binary: ./code
   rm vscode_cli.tar.gz
   ./code --version                   # verify
   ```
   For aarch64 nodes use `os=cli-alpine-arm64` instead (`cli-linux-x64` is not a valid
   identifier — Microsoft ships the static musl builds for Linux).

   The first run prints the VS Code Server license notice and then a GitHub device-login
   prompt — it does not block on an interactive confirmation, so it works fine inside a
   batch job. Because each job gets its own `--cli-data-dir`, authentication is not shared
   between tunnels: every new tunnel asks for a fresh device code (reopening a tracked
   tunnel reuses the stored one).

## Usage

1. **Run the script**:
   ```bash
   python codeserver_tunnel.py
   ```

2. **Reopen or start**: if any previously submitted tunnels are still in `squeue`,
   they are listed first. Enter the number of one to reopen its link (nothing is
   resubmitted), or press enter to start a new tunnel. Tunnels whose slurm job has
   ended are dropped from the list automatically.

3. **Select a job script** from the available options

4. **Optionally label the tunnel**: the label becomes the tunnel's registered name
   (`vscode.dev/tunnel/<label>`) and is appended to the slurm job name and the log
   filename. Press enter to skip and get a job-id-based name instead.

5. **Authentication**: The script will:
   - Submit your SLURM job with a unique job name
   - Report the job id and slurm state while waiting for the tunnel to start
   - Extract the GitHub authentication URL and code
   - Copy the code to your clipboard and open the authenticated link in your browser
   - Display the authentication code for manual entry
   - Record the session in `tunnel_sessions.json`

6. **Connect**: After authentication, you'll have access to VS Code running on the cluster node

### Files created

| File | Where | What |
|---|---|---|
| `tunnel_sessions.json` | locally, next to the script | tracked tunnels (job id, name, node, link, auth code) |
| `tunnel_output_<jobid>[_<label>].log` | cluster `$HOME`, downloaded locally | the `code tunnel` output the link is parsed from |
| `<remote_sbatch_script_path>_<job_name>.sh` | cluster | the per-submission copy of the chosen script |
| `~/.vscode-cli-data/<jobid>/` | cluster | per-job VS Code CLI data dir |

The two local files are covered by the repo's `.gitignore`, since they contain your own job and auth details.

## Running from Windows or Linux

The launcher itself is cross-platform; a few details differ from macOS.

**Windows**
- Line endings are handled: the launcher strips CR before uploading, and `.gitattributes`
  keeps `*.sh` at LF in your checkout. Without either, bash on the cluster would fail with
  ``$'\r': command not found``
- `pip install pyperclip` for the clipboard copy (it has native Windows support). Without it
  the launcher tries `clip`, and if that fails it just prints the code
- Use the fully qualified hostname (`euler.ethz.ch`) unless your machine's DNS appends the
  search domain
- Write the key path as a raw string, `r'C:\Users\you\.ssh\id_ed25519_euler'`, or with
  forward slashes. PuTTY `.ppk` keys must be converted to OpenSSH format
  (PuTTYgen → *Conversions* → *Export OpenSSH key*)

**Linux**
- `pip install pyperclip`, or have one of `xclip`, `xsel` or `wl-copy` available, for the
  clipboard copy

## Configuration Files

### Tunnel Scripts (`tunnel_scripts/`)

**Example: `tunnel_gpu_4h.sh`**
```bash
#!/usr/bin/env bash
#SBATCH --job-name=code-server        # overridden per submission by the launcher
#SBATCH --cpus-per-task=32
#SBATCH --mem-per-cpu=4G
#SBATCH --time=4:00:00
#SBATCH --partition=YOUR_PARTITION    # CONFIGURE THIS
#SBATCH --account=YOUR_ACCOUNT        # CONFIGURE THIS  
#SBATCH --gpus=rtx_4090:1            # CONFIGURE GPU TYPE

cd $HOME
source $HOME/.bashrc
# module load any_required_modules    # CONFIGURE IF NEEDED

# $NAME is passed in by the launcher when you give the tunnel a label
if [ -n "$NAME" ]; then
  TUNNEL_NAME="$NAME"
  OUTFILE="$HOME/tunnel_output_${SLURM_JOB_ID}_${NAME}.log"
else
  TUNNEL_NAME="code-server-${SLURM_JOB_ID}"
  OUTFILE="$HOME/tunnel_output_${SLURM_JOB_ID}.log"
fi

CLI_DATA_DIR="$HOME/.vscode-cli-data/${SLURM_JOB_ID}"
mkdir -p "$CLI_DATA_DIR"

./code tunnel --cli-data-dir "$CLI_DATA_DIR" --name "$TUNNEL_NAME" > "$OUTFILE" 2>&1
```

> **Important:** if you add your own tunnel script, keep the `$OUTFILE` naming
> scheme and the `--cli-data-dir` flag. The launcher waits for exactly
> `$HOME/tunnel_output_<jobid>[_<label>].log`, and without a per-job CLI data dir
> concurrent tunnels fight over the shared `~/.vscode-cli` lock.

### Required Modifications
Before using, you **MUST** update the following in each script:
- `--partition=YOUR_PARTITION_NAME` → your cluster's partition
- `--account=YOUR_ACCOUNT_NAME` → your cluster account  
- `--gpus=` → appropriate GPU type for your cluster
- Add any required `module load` commands
- Adjust memory, CPU, and time limits as needed

## Troubleshooting

### Common Issues
1. **"code command not found"** or **"./code: No such file or directory"**: the VS Code CLI
   is not at `$HOME/code` — see Setup step 3. Note `code-server` is not a substitute
2. **"Permission denied"**: Check SSH key permissions and paths
3. **"Invalid partition/account"**: Update SLURM directives in your scripts
4. **"Authentication failed"**: Verify GitHub account access

### Debugging Steps
1. Check SLURM job status: `squeue -u $USER`
2. View job details: `scontrol show job <job_id>`
3. Check output files on cluster: `cat ~/tunnel_output_<jobid>*.log`
4. Verify SSH connection manually: `ssh your_hostname`

## Advanced Configuration

### GitHub App Integration
For enhanced authentication, you can set up a GitHub App:
1. Create a GitHub App in your GitHub settings
2. Set environment variables: `GITHUB_APP_ID`, `GITHUB_APP_PRIVATE_KEY_PATH`
3. Uncomment and modify the GitHub App integration in the script

### Clipboard support
The authentication code is copied to your clipboard automatically. `pyperclip` is used when
available and works on all three platforms:
```bash
pip install pyperclip
```
Without it the launcher falls back to the platform's own tool — `pbcopy` (macOS), `clip`
(Windows), `xclip`/`xsel`/`wl-copy` (Linux) — and if none is available it prints the code
with a warning instead.

## Security Notes
- SSH keys should have appropriate permissions (600)
- Store GitHub App keys securely
- Use partition/account restrictions as needed
- Consider using dedicated service accounts for automated workflows