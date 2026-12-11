"""Count authored physical and nonblank lines; Python comment-only lines excluded."""
from pathlib import Path
import tokenize
import io
import json


def report(root):
    files = []
    for path in sorted(root.rglob('*')):
        if path.suffix not in {'.py', '.js', '.css', '.html'} or any(p in {'.venv','node_modules','__pycache__','.git'} for p in path.parts):
            continue
        source = path.read_text(encoding='utf-8')
        lines = source.splitlines()
        blank = sum(not line.strip() for line in lines)
        comments = set()
        if path.suffix == '.py':
            for token in tokenize.generate_tokens(io.StringIO(source).readline):
                if token.type == tokenize.COMMENT and not lines[token.start[0]-1][:token.start[1]].strip():
                    comments.add(token.start[0])
        files.append(dict(file=str(path.relative_to(root)), physical=len(lines), blank=blank, python_comment_only=len(comments), estimated_code=len(lines)-blank-len(comments), test=path.name.startswith('test_')))
    return dict(files=files, physical=sum(f['physical'] for f in files), estimated_production=sum(f['estimated_code'] for f in files if not f['test']), estimated_tests=sum(f['estimated_code'] for f in files if f['test']))


if __name__ == '__main__':
    print(json.dumps(report(Path(__file__).parent), indent=2))
