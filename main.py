import argparse
import sys
from rich.console import Console

from organizer import FolderOrganizer

console = Console()

def main():
    parser = argparse.ArgumentParser(description="AI-Powered Folder Manager using LM Studio.")
    parser.add_argument("--target", type=str, required=True, help="Target directory to organize.")
    parser.add_argument("--dry-run", action="store_true", help="Simulate the organization without actually moving files.")
    parser.add_argument("--undo", action="store_true", help="Undo the last organization operation in the target directory.")

    args = parser.parse_args()

    organizer = FolderOrganizer(target_dir=args.target, dry_run=args.dry_run)

    try:
        if args.undo:
            organizer.undo()
        else:
            organizer.organize()
    except Exception as e:
        console.print(f"[bold red]An unexpected error occurred:[/bold red] {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
