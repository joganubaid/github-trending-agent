"""Rich CLI for beautiful terminal output"""
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.syntax import Syntax
from rich.markdown import Markdown
from rich import box
from typing import List, Dict, Any, Optional
import json


class RichCLI:
    """Beautiful CLI output using Rich library"""
    
    def __init__(self):
        self.console = Console()
    
    def print_banner(self):
        """Print application banner"""
        banner = """
╔═══════════════════════════════════════════════════════════╗
║        🔥 GitHub Trending Agent 🔥                        ║
║     Discover, Clone, and Test Trending Repositories       ║
╚═══════════════════════════════════════════════════════════╝
        """
        self.console.print(Panel(banner, style="bold blue"))
    
    def print_trending_table(self, repos: List[Dict], title: str = "🔥 Trending Repositories"):
        """Print trending repos as a beautiful table"""
        table = Table(title=title, box=box.ROUNDED, show_header=True, header_style="bold magenta")
        
        table.add_column("#", style="dim", width=4)
        table.add_column("Repository", style="cyan", no_wrap=True)
        table.add_column("Language", style="green")
        table.add_column("⭐ Stars", justify="right", style="yellow")
        table.add_column("🔥 Today", justify="right", style="red")
        table.add_column("Description", max_width=40)
        
        for i, repo in enumerate(repos, 1):
            description = repo.get('description', '')
            truncated_desc = (description[:40] + '...') if len(description) > 40 else description
            
            table.add_row(
                str(i),
                repo.get('name', 'N/A'),
                repo.get('language', 'Unknown'),
                repo.get('total_stars', '0'),
                repo.get('stars_today', '0'),
                truncated_desc
            )
        
        self.console.print(table)
    
    def print_processing_results(self, results: Dict[str, Any]):
        """Print processing results summary"""
        summary = results.get('summary', {})
        
        # Summary panel
        summary_text = f"""
[bold green]✅ Successful:[/] {summary.get('successful', 0)}
[bold red]❌ Failed:[/] {summary.get('failed', 0)}
[bold yellow]⏭️  Skipped:[/] {summary.get('skipped', 0)}
[bold blue]📊 Total:[/] {summary.get('total_fetched', 0)}
        """
        self.console.print(Panel(summary_text, title="📈 Processing Summary", border_style="blue"))
        
        # Processed repos table
        if results.get('processed'):
            table = Table(title="✅ Successfully Processed", box=box.SIMPLE)
            table.add_column("Repository", style="cyan")
            table.add_column("Type", style="green")
            table.add_column("Docker", style="blue")
            
            for repo in results['processed']:
                table.add_row(
                    repo.get('name', 'N/A'),
                    repo.get('project_type', 'unknown'),
                    "🐳" if repo.get('has_docker') else "-"
                )
            self.console.print(table)
        
        # Failed repos
        if results.get('failed'):
            table = Table(title="❌ Failed", box=box.SIMPLE, border_style="red")
            table.add_column("Repository", style="cyan")
            table.add_column("Stage", style="yellow")
            table.add_column("Error", style="red", max_width=50)
            
            for repo in results['failed']:
                table.add_row(
                    repo.get('repo_name', 'N/A'),
                    repo.get('stage', 'unknown'),
                    repo.get('error', '')[:50]
                )
            self.console.print(table)
    
    def print_statistics(self, stats: Dict[str, Any]):
        """Print statistics dashboard"""
        # Main stats
        stats_text = f"""
[bold]📊 Database Statistics[/]

[cyan]Total Repositories:[/] {stats.get('total_repos', 0)}
[cyan]Total Processed:[/] {stats.get('total_processed', 0)}
[green]Successful:[/] {stats.get('success_count', 0)}
[red]Failed:[/] {stats.get('failed_count', 0)}
        """
        self.console.print(Panel(stats_text, border_style="blue"))
        
        # Language breakdown
        if stats.get('languages'):
            table = Table(title="🌐 Languages", box=box.SIMPLE)
            table.add_column("Language", style="cyan")
            table.add_column("Count", justify="right", style="green")
            
            for lang, count in stats['languages'].items():
                table.add_row(lang or "Unknown", str(count))
            self.console.print(table)
    
    def print_repo_details(self, repo: Dict[str, Any]):
        """Print detailed repo information"""
        details = f"""
[bold cyan]{repo.get('name', 'N/A')}[/]
[dim]{repo.get('url', '')}[/]

[yellow]⭐ Stars:[/] {repo.get('total_stars', '0')} ([red]+{repo.get('stars_today', '0')} today[/])
[blue]🍴 Forks:[/] {repo.get('forks', '0')}
[green]💻 Language:[/] {repo.get('language', 'Unknown')}

[bold]Description:[/]
{repo.get('description', 'No description')}
        """
        self.console.print(Panel(details, title="📦 Repository Details", border_style="cyan"))
    
    def print_state_history(self, states: List[Dict]):
        """Print state transition history"""
        table = Table(title="📜 State History", box=box.ROUNDED)
        table.add_column("Time", style="dim")
        table.add_column("Status", style="green")
        table.add_column("Type", style="cyan")
        table.add_column("Docker", style="blue")
        table.add_column("Duration", style="yellow", justify="right")
        
        for state in states:
            # Handle both state transitions and processing results
            timestamp = state.get('processed_at') or state.get('timestamp', '')
            status = state.get('status') or state.get('to_state', '')
            project_type = state.get('project_type', '-')
            has_docker = "🐳" if state.get('has_docker') else "-"
            duration = f"{state.get('duration_ms', 0)}ms" if state.get('duration_ms') else "-"
            
            table.add_row(
                timestamp[:19] if timestamp else '-',
                status,
                project_type,
                has_docker,
                duration
            )
        self.console.print(table)
    
    def create_progress(self) -> Progress:
        """Create a progress bar for long operations"""
        return Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=self.console
        )
    
    def print_error(self, message: str, code: str = None):
        """Print error message"""
        error_text = f"[bold red]Error[/]"
        if code:
            error_text += f" [{code}]"
        error_text += f": {message}"
        self.console.print(Panel(error_text, border_style="red"))
    
    def print_success(self, message: str):
        """Print success message"""
        self.console.print(f"[bold green]✅ {message}[/]")
    
    def print_warning(self, message: str):
        """Print warning message"""
        self.console.print(f"[bold yellow]⚠️  {message}[/]")
    
    def print_json(self, data: Any):
        """Print formatted JSON"""
        json_str = json.dumps(data, indent=2, ensure_ascii=False)
        syntax = Syntax(json_str, "json", theme="monokai", line_numbers=True)
        self.console.print(syntax)
