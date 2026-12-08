"""Build the article page (site/index.html) from article/article.md: Markdown with LaTeX math, rendered by KaTeX."""
import pypandoc

from common import console, stage
from imdb_analytics.paths import ROOT, SITE_DIR

ARTICLE_DIR = ROOT / "article"


def main() -> None:
    with stage("article"):
        pypandoc.convert_file(str(ARTICLE_DIR / "article.md"), "html", outputfile=str(SITE_DIR / "index.html"),
                              extra_args=["--standalone", f"--template={ARTICLE_DIR / 'template.html'}", "--katex"])
    console.print("[bold green]Article built.[/] Next: [bold]make preview[/]")


if __name__ == "__main__":
    main()