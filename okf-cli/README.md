# Open Knowledge Format (OKF) CLI

The `okf-cli` is a collection of command-line tools designed to manage, validate, search, and automate maintenance for markdown repositories following the Open Knowledge Format.

## Installation

You can run the tools locally in the repository, or install them globally using `uv`.

### Local Execution
Navigate to the `okf-cli` directory and use `uv run`:
```bash
cd okf-cli
uv run okf --help
```

### Global Installation (Recommended)
You can install the package as a global tool using `uv`, which allows you to run the commands directly from anywhere on your system:
```bash
cd okf-cli
uv tool install .
```
Make sure your `uv` binary directory (usually `~/.local/bin` or `~/.cargo/bin`) is in your system's `PATH`.

---

## Tools

### 1. `okf` (Main Manager)
The primary CLI tool for interacting with OKF concepts and bundles.

#### Commands:
* **`create`**: Generate a new OKF concept or bundle with pre-filled frontmatter.
  ```bash
  # Create a standalone markdown file
  okf create my_concept.md --type Concept --title "My New Concept" -d "A short description"
  
  # Create a bundle (creates a directory with an index.md)
  okf create my_project --type Project --bundle
  ```

* **`tag`**: Add, remove, or list tags in the YAML frontmatter.
  ```bash
  okf tag list file.md
  okf tag add file.md "python" "cli"
  okf tag remove file.md "cli"
  ```

* **`validate`**: Check if files or directories strictly conform to the OKF specification.
  ```bash
  # Validate a specific file
  okf validate my_file.md
  
  # Recursively validate a directory
  okf validate ./personal/projects/
  ```

* **`search`**: Search through OKF files based on tags and types.
  ```bash
  # Search by type
  okf search ./ --type Project
  
  # Search by multiple tags (AND logic)
  okf search ./ --tag python --tag cli
  ```

---

### 2. `check_stale` (Activity Monitor)
Monitors the repository for inactivity by checking the underlying `git` history of OKF bundles. It highlights bundles that haven't been modified recently and generates automatic `log.md` files summarizing recent git commits.

```bash
# Check the current directory for bundles inactive for > 30 days (default)
check_stale

# Specify a custom path and inactivity threshold
check_stale --path /path/to/brain --days 15
```

---

### 3. `generate_okf` (Index Generator)
A specialized automation script tailored for the `my-brain` repository structure. It programmatically generates the required OKF `index.md` files for various sections such as:
- The `/personal/people/` directory and individual person folders.
- The Spanish Citizenship (LMD) project.
- The La Perla business project.
- A centralized Miscellaneous Assets Index.

```bash
generate_okf
```
*(Note: This tool relies on hardcoded paths mapping to the `my-brain` repository and is primarily meant for internal automation).*

## Dependencies
- `python >= 3.12`
- `pyyaml`
- `uv` (for package management)
