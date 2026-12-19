import re
import subprocess
import sys
from typing import Optional, Sequence

PROJECT_SECTION_PATTERN = re.compile(r'(\[project\].*?)(?=\n\[|\Z)', re.DOTALL)
VERSION_LINE_PATTERN = re.compile(r'^(version\s*=\s*")([^"]+)(")', re.MULTILINE)
CONVENTIONAL_HEADER_PATTERN = re.compile(r'^([a-zA-Z0-9_-]+)(?:\([^)]+\))?(!?):')
TAG_PATTERN = re.compile(r'v[0-9]+(?:\.[0-9]+)*')


def run_cmd(cmd: Sequence[str]) -> tuple[str, str, int]:
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, shell=False)
    return result.stdout.strip(), result.stderr.strip(), result.returncode


def get_latest_tag() -> Optional[str]:
    stdout, _, code = run_cmd(['git', 'describe', '--tags', '--match', 'v[0-9]*', '--abbrev=0'])
    if code == 0 and stdout and TAG_PATTERN.fullmatch(stdout):
        return stdout
    stdout, _, code = run_cmd(['git', 'tag', '--list', 'v[0-9]*', '--sort=-v:refname'])
    if code == 0 and stdout:
        for line in stdout.splitlines():
            candidate = line.strip()
            if TAG_PATTERN.fullmatch(candidate):
                return candidate
    return None


def get_commits_since(tag: Optional[str]) -> list[str]:
    cmd = (
        ['git', 'log', f'{tag}..HEAD', '--format====COMMIT_START===%n%B']
        if tag
        else ['git', 'log', '-n', '50', '--format====COMMIT_START===%n%B']
    )
    stdout, _, _ = run_cmd(cmd)
    if not stdout:
        return []
    return [c.strip() for c in stdout.split('===COMMIT_START===\n') if c.strip() and '[skip ci]' not in c]


def parse_version(version_str: str) -> list[int]:
    parts = version_str.strip().lstrip('v').split('.')
    ints: list[int] = []
    for part in parts:
        try:
            ints.append(int(part))
        except ValueError:
            ints.append(0)
    while len(ints) < 4:
        ints.append(0)
    return ints[:4]


def determine_bump(commit_messages: Sequence[str]) -> str:
    if not commit_messages:
        return 'REVISION'

    has_breaking = False
    has_feat = False
    has_fix = False

    for msg in commit_messages:
        if '[skip ci]' in msg:
            continue
        lines = msg.splitlines()
        if not lines:
            continue
        header = lines[0].strip()

        if 'BREAKING CHANGE' in msg or 'BREAKING-CHANGE' in msg:
            has_breaking = True
            continue

        lower_msg = msg.lower()
        if 'cve-' in lower_msg or 'security' in lower_msg or 'vulnerability' in lower_msg:
            has_fix = True

        match = CONVENTIONAL_HEADER_PATTERN.match(header)
        if match:
            commit_type = match.group(1).lower()
            if match.group(2) == '!':
                has_breaking = True
            elif commit_type == 'feat':
                has_feat = True
            elif commit_type == 'fix':
                has_fix = True

    if has_breaking:
        return 'MAJOR'
    if has_feat:
        return 'MINOR'
    if has_fix:
        return 'PATCH'
    return 'REVISION'


def compute_next_version(version_parts: Sequence[int], bump_type: str) -> str:
    major, minor, patch, revision = version_parts[:4]
    if bump_type == 'MAJOR':
        parts = [major + 1, 0, 0, 0]
    elif bump_type == 'MINOR':
        parts = [major, minor + 1, 0, 0]
    elif bump_type == 'PATCH':
        parts = [major, minor, patch + 1, 0]
    else:
        parts = [major, minor, patch, revision + 1]
    return '.'.join(map(str, parts))


def update_pyproject_version(content: str, new_version: str) -> str:
    section_match = PROJECT_SECTION_PATTERN.search(content)
    if not section_match:
        raise ValueError('Seção [project] não encontrada em pyproject.toml.')

    section_text = section_match.group(1)
    updated_section, count = VERSION_LINE_PATTERN.subn(rf'\g<1>{new_version}\g<3>', section_text, count=1)
    if count == 0:
        raise ValueError('Propriedade version = "..." não encontrada em [project].')

    return content[:section_match.start(1)] + updated_section + content[section_match.end(1):]


def main() -> None:
    pyproject_file = 'pyproject.toml'
    with open(pyproject_file, 'r', encoding='utf-8') as f:
        content = f.read()

    latest_tag = get_latest_tag()
    section_match = PROJECT_SECTION_PATTERN.search(content)
    current_in_file = None
    if section_match:
        m = VERSION_LINE_PATTERN.search(section_match.group(1))
        if m:
            current_in_file = m.group(2)

    base_version = latest_tag or current_in_file or '1.0.0.0'
    commits = get_commits_since(latest_tag)
    bump_type = determine_bump(commits)
    new_version = compute_next_version(parse_version(base_version), bump_type)

    updated = update_pyproject_version(content, new_version)
    with open(pyproject_file, 'w', encoding='utf-8') as f:
        f.write(updated)
    with open('new_version.txt', 'w', encoding='utf-8') as f:
        f.write(new_version)

    print(f'Versão atualizada de {base_version} para {new_version} ({bump_type}).')


if __name__ == '__main__':
    main()
