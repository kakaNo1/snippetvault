# SnippetVault

Personal code snippet manager for the terminal. Save, search, and browse snippets with syntax highlighting.

## Install

```bash
pip install .
```

## Usage

```bash
# Save a snippet
snip save "hello.py" -c 'print("hello")' -t python,basics

# Save from file
snip save "auth.go" -f ./auth.go -t golang,auth

# Save from stdin
echo 'SELECT * FROM users;' | snip save "query.sql" -p -t sql,users

# List all snippets
snip list

# Filter by tag
snip list -t python

# Filter by language
snip ls -l go

# Show snippet with syntax highlighting
snip show 1

# Copy snippet to clipboard
snip show 1 -c

# Search snippets
snip search "login"

# Edit snippet in $EDITOR
snip edit 2

# Delete snippet
snip delete 3

# Show stats
snip stats

# List all languages
snip languages
```

Data is stored in `~/.snippetvault/snippets.db` (SQLite).

## Features

- Syntax highlighting via [Rich](https://github.com/Textualize/rich)
- Clipboard copy (requires `xclip`/`xsel` on Linux, `pbcopy` on macOS)
- Edit with `$EDITOR`
- Search by title or content
- Filter by tag or language
- Pipe content from stdin

## License

MIT