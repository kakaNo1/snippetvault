import argparse
import sys

from rich.console import Console
from rich.syntax import Syntax
from rich.table import Table
from rich.panel import Panel
from rich import box

from . import db, __version__

console = Console()


def cmd_save(args: argparse.Namespace) -> None:
    if args.file:
        content = args.file.read()
    elif args.pipe:
        content = sys.stdin.read()
    elif args.content:
        content = args.content
    else:
        console.print("[red]Provide content via --content, --file, or pipe (--pipe).[/]")
        return

    tags = [t.strip() for t in args.tags.split(",")] if args.tags else []
    lang = args.language or _guess_lang(args.title)

    snip = db.save_snippet(args.title, content, lang, tags)
    console.print(f"[green]Saved[/] snippet #{snip['id']} [bold]{snip['title']}[/] ({snip['language']})")


def cmd_show(args: argparse.Namespace) -> None:
    snip = db.get_snippet(args.id)
    if not snip:
        console.print(f"[red]Snippet #{args.id} not found[/]")
        return
    tags = ", ".join(__import__("json").loads(snip["tags"]))
    console.print(Panel.fit(
        f"[bold]{snip['title']}[/]  [dim]#{snip['id']}[/]",
        subtitle=f"lang: {snip['language'] or 'plain'} | tags: {tags or '-'}",
        border_style="blue",
    ))
    lexer = snip["language"] if snip["language"] else "text"
    console.print(Syntax(snip["content"], lexer, theme="monokai", line_numbers=True))
    if args.copy:
        try:
            import subprocess
            subprocess.run(_copy_cmd(), input=snip["content"], text=True, check=True)
            console.print("[green]Copied to clipboard[/]")
        except Exception:
            console.print("[red]Failed to copy to clipboard[/]")


def cmd_list(args: argparse.Namespace) -> None:
    snippets = db.list_snippets(tag=args.tag, language=args.language, limit=args.limit)
    if not snippets:
        console.print("[dim]No snippets found.[/]")
        return

    table = Table(title="SnippetVault", box=box.SIMPLE, show_header=True, header_style="bold cyan")
    table.add_column("ID", style="dim", width=5)
    table.add_column("Title", style="bold white")
    table.add_column("Lang", style="yellow", width=10)
    table.add_column("Tags", style="green")
    table.add_column("Updated", style="dim", width=20)

    for s in snippets:
        tags = ", ".join(__import__("json").loads(s["tags"]))
        table.add_row(str(s["id"]), s["title"], s["language"], tags, s["updated_at"])

    console.print(table)


def cmd_search(args: argparse.Namespace) -> None:
    snippets = db.search_snippets(args.keyword, args.limit)
    if not snippets:
        console.print(f"[dim]No snippets matching '{args.keyword}'.[/]")
        return

    console.print(Panel(f"Search: '[bold]{args.keyword}[/]'", border_style="blue"))
    for s in snippets:
        tags = ", ".join(__import__("json").loads(s["tags"]))
        console.print(f"  [dim]#{s['id']}[/] [bold]{s['title']}[/] [yellow]{s['language']}[/] [green]{tags}[/]")


def cmd_edit(args: argparse.Namespace) -> None:
    snip = db.get_snippet(args.id)
    if not snip:
        console.print(f"[red]Snippet #{args.id} not found[/]")
        return

    import tempfile, os, subprocess
    content = snip["content"]
    with tempfile.NamedTemporaryFile(mode="w+", suffix=".tmp", delete=False) as f:
        f.write(content)
        f.flush()
        fname = f.name

    editor = os.environ.get("EDITOR", "vim")
    subprocess.run([editor, fname])

    with open(fname) as f:
        new_content = f.read()
    os.unlink(fname)

    if new_content != content:
        db.update_snippet(args.id, content=new_content)
        console.print(f"[green]Updated[/] snippet #{args.id}")
    else:
        console.print(f"[dim]No changes to snippet #{args.id}[/]")


def cmd_delete(args: argparse.Namespace) -> None:
    if db.delete_snippet(args.id):
        console.print(f"[green]Deleted snippet #{args.id}[/]")
    else:
        console.print(f"[red]Snippet #{args.id} not found[/]")


def cmd_stats(args: argparse.Namespace) -> None:  # noqa: ARG001
    s = db.stats()
    console.print(Panel.fit("SnippetVault Stats", border_style="magenta"))
    console.print(f"  [bold]Total snippets:[/] {s['total_snippets']}")
    console.print(f"  [bold]Languages:[/]      {s['languages']}")
    if s["top_tags"]:
        console.print("\n  [bold]Top tags:[/]")
        for tag, count in s["top_tags"]:
            console.print(f"    [green]{tag}[/]: {count}")


def cmd_languages(args: argparse.Namespace) -> None:  # noqa: ARG001
    langs = db.all_languages()
    if not langs:
        console.print("[dim]No languages recorded.[/]")
    else:
        console.print("\n".join(langs))


def _guess_lang(title: str) -> str:
    ext_map = {
        ".py": "python", ".js": "javascript", ".ts": "typescript",
        ".go": "go", ".rs": "rust", ".java": "java", ".c": "c",
        ".cpp": "cpp", ".sh": "bash", ".sql": "sql", ".html": "html",
        ".css": "css", ".json": "json", ".yaml": "yaml", ".yml": "yaml",
        ".toml": "toml", ".md": "markdown", ".rb": "ruby", ".php": "php",
        ".kt": "kotlin", ".swift": "swift", ".r": "r",
    }
    for ext, lang in ext_map.items():
        if title.lower().endswith(ext):
            return lang
    return ""


def _copy_cmd() -> list[str]:
    import platform
    if platform.system() == "Darwin":
        return ["pbcopy"]
    if platform.system() == "Linux":
        cmd = ["xclip", "-selection", "clipboard"]
        try:
            import subprocess
            subprocess.run(["which", "xclip"], capture_output=True, check=True)
            return cmd
        except Exception:
            pass
        return ["xsel", "--clipboard", "--input"]
    return ["clip"]


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="snip",
        description="Personal code snippet manager for the terminal.",
    )
    parser.add_argument("--version", action="version", version=f"snippetvault {__version__}")
    sub = parser.add_subparsers(dest="command")

    p_save = sub.add_parser("save", aliases=["add"], help="Save a new snippet")
    p_save.add_argument("title", help="Snippet title (e.g., 'hello.py')")
    p_save.add_argument("-c", "--content", help="Content as string")
    p_save.add_argument("-f", "--file", type=argparse.FileType("r"), help="Read content from file")
    p_save.add_argument("-p", "--pipe", action="store_true", help="Read content from stdin")
    p_save.add_argument("-t", "--tags", help="Comma-separated tags")
    p_save.add_argument("-l", "--language", help="Language for syntax highlighting")

    p_show = sub.add_parser("show", aliases=["cat"], help="Show snippet content")
    p_show.add_argument("id", type=int, help="Snippet ID")
    p_show.add_argument("-c", "--copy", action="store_true", help="Copy to clipboard")

    p_list = sub.add_parser("list", aliases=["ls"], help="List snippets")
    p_list.add_argument("-t", "--tag", help="Filter by tag")
    p_list.add_argument("-l", "--language", help="Filter by language")
    p_list.add_argument("-n", "--limit", type=int, default=50, help="Max results")

    p_search = sub.add_parser("search", aliases=["s", "find"], help="Search snippets")
    p_search.add_argument("keyword", help="Search keyword")
    p_search.add_argument("-n", "--limit", type=int, default=30, help="Max results")

    p_edit = sub.add_parser("edit", aliases=["e"], help="Edit snippet in $EDITOR")
    p_edit.add_argument("id", type=int, help="Snippet ID")

    p_del = sub.add_parser("delete", aliases=["rm"], help="Delete a snippet")
    p_del.add_argument("id", type=int, help="Snippet ID")

    sub.add_parser("stats", aliases=["st"], help="Show statistics")
    sub.add_parser("languages", aliases=["langs"], help="List all languages used")

    args = parser.parse_args()

    commands = {
        "save": cmd_save, "add": cmd_save,
        "show": cmd_show, "cat": cmd_show,
        "list": cmd_list, "ls": cmd_list,
        "search": cmd_search, "s": cmd_search, "find": cmd_search,
        "edit": cmd_edit, "e": cmd_edit,
        "delete": cmd_delete, "rm": cmd_delete,
        "stats": cmd_stats, "st": cmd_stats,
        "languages": cmd_languages, "langs": cmd_languages,
    }

    fn = commands.get(args.command)
    if fn:
        fn(args)
    else:
        parser.print_help()