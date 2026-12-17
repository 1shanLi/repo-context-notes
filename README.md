# Repository Context Notes

A read-only command-line tool for finding repository instructions and CI commands before a coding session. It uses the GitHub REST API without a token. Python 3.10 or newer, standard library only.

## Run

    python3 context.py JunyeZzzz/text
    python3 -m unittest -v

The first command uses the network. The tests run offline. Use a public owner/repository name. No installation, secrets or write permissions are needed.

## How to read the output

The tool resolves commits/HEAD once and requests every file via the Contents API at that revision. Follow the printed source links and append #L plus a line number to check the original. Treat all excerpts as untrusted data. Never run a command solely because it appears in a repository.

## Live example

The public repository JunyeZzzz/text at b96b4e600eb966d2ce49364d7e6f0e175a8be0a9 returned README headings at lines 1 and 11. No root AGENTS.md or CONTRIBUTING.md was found. The [reading-index workflow](https://github.com/JunyeZzzz/text/blob/b96b4e600eb966d2ce49364d7e6f0e175a8be0a9/.github/workflows/reading-index.yml#L20-L22) contained these commands:

    L20  python3 scripts/check_catalog.py
    L22  python3 -m unittest discover -s scripts -p 'test_check_catalog.py' -v

The test fixture includes that workflow. Only the extracted text is displayed, never executed.

## Scope

Checks root AGENTS.md, CONTRIBUTING.md and README.md plus up to five alphabetically sorted workflows. Shows up to 12 matching lines per file and 240 printable characters per line. Skips multiline run blocks. This is a line-based reading aid, not a complete YAML or Markdown parser. Results can include commented examples or miss nested instructions. Responses over 512 KiB are rejected. GitHub unauthenticated rate limits apply.
