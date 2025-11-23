# Contributing to Video Forensics Analysis System

Thank you for your interest in contributing!

## Development Setup

1. Fork the repository
2. Clone your fork
3. Create a virtual environment
4. Install dependencies: `pip install -r requirements.txt`
5. Run migrations: `python manage.py migrate`
6. Create a branch for your feature

## Code Style

- Follow PEP 8 for Python code
- Use meaningful variable names
- Add docstrings to functions
- Keep functions focused and small

## Testing

Before submitting a PR:
1. Test the pipeline with sample videos
2. Verify all visualizations generate correctly
3. Check for memory leaks with large videos
4. Ensure Django checks pass: `python manage.py check`

## Pull Request Process

1. Update documentation if needed
2. Add tests for new features
3. Ensure all existing tests pass
4. Update README.md with any new dependencies
5. Submit PR with clear description

## Areas for Contribution

- Performance optimization
- Additional visualization types
- Support for more video formats
- Cloud deployment configurations
- GNN model implementations
- Anomaly detection algorithms
- UI/UX improvements

## Questions?

Open an issue for discussion before starting major changes.
