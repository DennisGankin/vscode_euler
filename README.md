# VS Code Server Connection Methods for HPC Clusters

This repository provides three different methods to connect to VS Code Server running on HPC clusters (specifically designed for ETH Zurich's Euler cluster, but adaptable to other SLURM-based clusters).

## Methods Overview

### 1. CodeServer Starter (`codeserver_starter/`)
- **Purpose**: Basic method for starting VS Code Server via SSH and SLURM
- **Best for**: Simple setups, beginners
- **Features**: Automatic script selection, SSH tunnel creation, basic job monitoring

### 2. CodeServer Tunnel (`codeserver_tunnel/`)
- **Purpose**: Enhanced method with VS Code tunnel support and GitHub authentication
- **Best for**: Users who want seamless GitHub integration and tunnel connections
- **Features**: GitHub OAuth integration, automatic browser opening, tunnel authentication

### 3. Euler Tunnel (`euler_tunnel/`)
- **Purpose**: ETH Zurich specific method using euler-tunnel
- **Best for**: ETH Zurich users with euler-tunnel access
- **Features**: Integration with euler-tunnel, VS Code remote connection, optimized for Euler cluster

## Prerequisites

### General Requirements
- Python 3.6+
- SSH access to your HPC cluster
- SLURM job scheduler on the cluster
- VS Code installed locally (for some methods)

### Python Dependencies
```bash
pip install paramiko requests PyJWT
```

### Additional Requirements by Method
- **CodeServer Tunnel**: GitHub account, optional GitHub App setup
- **Euler Tunnel**: euler-tunnel installed on cluster, VS Code with Remote-SSH extension

## Quick Start

1. Choose the method that best fits your needs
2. Navigate to the appropriate directory (`codeserver_starter/`, `codeserver_tunnel/`, or `euler_tunnel/`)
3. Follow the README in that directory for specific setup instructions
4. Configure the Python script with your cluster details (see `CONFIGURATION.md`)
5. Add your SLURM job scripts to the appropriate `scripts/` directory
6. Run the Python script

## Configuration

Each method requires you to configure:
- Username on the cluster
- SSH connection details (hostname, key path)
- Remote paths for script uploads
- SLURM job parameters (partition, account, etc.)

**See `CONFIGURATION.md` for detailed setup instructions and cluster-specific examples.**

## Directory Structure

```
codeserver_euler/
├── README.md                    # This file
├── CONFIGURATION.md             # Detailed setup guide
├── requirements.txt             # Python dependencies
├── shared/                      # Shared utilities
│   └── github_connect.py        # GitHub App authentication
├── codeserver_starter/          # Method 1: Basic starter
│   ├── README.md
│   ├── codeserver_starter.py
│   └── scripts/
│       ├── start_vc_server_4h.sh
│       └── start_vc_server_gpu_4h.sh
├── codeserver_tunnel/           # Method 2: Tunnel with GitHub
│   ├── README.md
│   ├── codeserver_tunnel.py
│   └── tunnel_scripts/
│       ├── tunnel_gpu_4h.sh
│       ├── tunnel_gpu_24h.sh
│       └── tunnel_simple.sh
└── euler_tunnel/                # Method 3: Euler-specific
    ├── README.md
    ├── euler_tunnel.py
    └── euler_tunnel_scripts/
        ├── tunnel_24h.sbatch
        ├── tunnel_gpu_4h.sbatch
        └── tunnel_gpu_24h.sbatch
```

## Method Comparison

| Feature | CodeServer Starter | CodeServer Tunnel | Euler Tunnel |
|---------|-------------------|-------------------|--------------|
| **Setup Complexity** | Simple | Moderate | Advanced |
| **GitHub Integration** | No | Yes | No |
| **Browser Access** | Manual tunnel | Automatic | VS Code Remote |
| **Authentication** | None/Password | GitHub OAuth | SSH-based |
| **ETH Euler Optimized** | Partial | Partial | Yes |
| **Best For** | Beginners | GitHub users | ETH users |
- Fill the variables at the beginning of ``codeserver_starter.py`` with your private data
  - your user name
  - your private key (on your local computer), if there is no key par, leave empty
  - path to where scripts will be copied to on euler
- Create a directory on euler that matches the path you entered in ``codeserver_starter.py``

You should be good to go.