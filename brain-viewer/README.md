# Brain Viewer

Brain Viewer is a full-stack web application designed to view, search, and navigate an Open Knowledge Format (OKF) markdown repository. It uses a FastAPI backend with SQLite full-text search and a Svelte frontend.

## Configuration

The backend is configured via a `config.yaml` file (or environmentally). By default, it looks for `config.yaml` in the current directory.

Create a `config.yaml` file in this directory with the following content:

```yaml
brain_dir: "/path/to/your/markdown/brain"
db_path: "brain.db"
```

You can also specify the config file path using the `CONFIG_FILE` environment variable:
```bash
export CONFIG_FILE=/path/to/my/custom_config.yaml
```

## Operation

We provide a `Makefile` with commands to easily manage the software. Ensure you have `uv` installed for Python package management, and `npm` for Node.js.

### Installation

Install all frontend and backend dependencies:
```bash
make install
```

### Running the Application

To run both the backend API and the frontend UI concurrently for development:
```bash
make dev
```
- Frontend will be available at `http://localhost:5173`
- Backend API will be available at `http://localhost:8000`

If you want to run them separately:
```bash
make dev-backend
make dev-frontend
```

### Database Management

The database (`brain.db` by default) automatically synchronizes with your markdown repository when the backend starts. 

If you want to manually force a re-ingestion of the repository:
```bash
make db-update
```

To delete the current database file entirely:
```bash
make db-clean
```

### Cleaning Up

To remove all generated files, virtual environments, and node modules:
```bash
make clean
```
