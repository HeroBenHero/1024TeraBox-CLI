# CLI Installation & Setup

## Installation

The CLI tool is available as a Python package.

```bash
pip install 1024teraboxcli
```

Or install from source:

```bash
git clone https://github.com/HeroBenHero/1024TeraboxCLI.git
cd 1024TeraboxCLI
pip install .
```

## Initial Setup

Before using the tool, you must configure at least one "remote" account. A remote is a named configuration for a specific Terabox account (e.g., `personal`, `work`).

### Adding a Remote

Use the interactive config wizard:

```bash
teraboxcli config new personal
```

You will be prompted to enter your credentials or paste cookie/token strings if manual mode is selected.

### Verifying Configuration

Check your configured accounts:

```bash
teraboxcli config show
```

### Refreshing Credentials

If your session expires:

```bash
teraboxcli config refresh personal
```
