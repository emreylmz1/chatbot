#!/usr/bin/env python3
"""Yerel bilgi tabanı: txt dosyalarını öğren, sorulara cevap ver."""

import sys

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

from src.ingest import ingest_documents
from src.llm import ask as llm_ask
from src.store import document_count, search

console = Console()


def cmd_ogren(clear: bool = False) -> None:
    console.print("\n[bold cyan]Belgeler öğreniliyor...[/bold cyan]")
    console.print("[dim]Embedding modeli ilk seferde indirilebilir (~470 MB)[/dim]\n")

    result = ingest_documents(clear=clear)

    if result.get("error"):
        console.print(f"[yellow]{result['error']}[/yellow]")
        return

    console.print(
        Panel(
            f"[green]✓[/green] {result['files']} dosya işlendi\n"
            f"[green]✓[/green] {result['chunks']} parça oluşturuldu\n"
            f"[green]✓[/green] Veritabanında toplam: {result['total_in_db']} parça",
            title="Öğrenme tamamlandı",
            border_style="green",
        )
    )


def cmd_sor(question: str | None = None) -> None:
    if document_count() == 0:
        console.print(
            "[yellow]Henüz öğrenilmiş belge yok.[/yellow]\n"
            "Önce txt dosyalarını 'documents/' klasörüne koyun, sonra:\n"
            "  [bold]python main.py ogren[/bold]"
        )
        return

    if not question:
        question = Prompt.ask("\n[bold cyan]Sorunuz[/bold cyan]")

    console.print("\n[dim]İlgili bölümler aranıyor...[/dim]")
    results = search(question)

    if results:
        console.print("\n[bold]Bulunan kaynaklar:[/bold]")
        for i, r in enumerate(results, 1):
            source = r["metadata"].get("source", "?")
            score = r["score"] * 100
            preview = r["text"][:80].replace("\n", " ")
            console.print(f"  {i}. [dim]{source}[/dim] ({score:.0f}%) — {preview}...")

    console.print("\n[dim]Cevap üretiliyor (GPU)...[/dim]")
    answer = llm_ask(question, results)

    console.print(
        Panel(answer, title="Cevap", border_style="cyan")
    )


def cmd_sohbet() -> None:
    if document_count() == 0:
        console.print(
            "[yellow]Henüz öğrenilmiş belge yok.[/yellow] Önce 'python main.py ogren' çalıştırın."
        )
        return

    console.print(
        Panel(
            "Belgeleriniz hakkında soru sorun.\n"
            "Çıkmak için: [bold]exit[/bold] veya [bold]çık[/bold]",
            title="Sohbet modu",
            border_style="blue",
        )
    )

    while True:
        question = Prompt.ask("\n[bold cyan]Soru[/bold cyan]")
        if question.lower() in ("exit", "quit", "çık", "cik"):
            console.print("[dim]Görüşmek üzere![/dim]")
            break
        if not question.strip():
            continue

        results = search(question)
        console.print("[dim]Cevap üretiliyor (GPU)...[/dim]")
        answer = llm_ask(question, results)
        console.print(f"\n[bold green]→[/bold green] {answer}\n")


def print_help() -> None:
    console.print(
        Panel(
            "[bold]python main.py ogren[/bold]       — documents/ klasöründeki txt dosyalarını öğren\n"
            "[bold]python main.py ogren --temizle[/bold] — eski veriyi sil, yeniden öğren\n"
            "[bold]python main.py sor[/bold]          — tek soru sor\n"
            "[bold]python main.py sor \"soru\"[/bold]   — doğrudan soru sor\n"
            "[bold]python main.py sohbet[/bold]       — sürekli soru-cevap modu\n"
            "[bold]python main.py serve[/bold]        — web arayüzü (sadece aynı ağ)\n"
            "[bold]python main.py serve-public[/bold] — internet linki (arkadaşınız için)",
            title="Yerel Bilgi Asistanı",
            border_style="magenta",
        )
    )


def main() -> None:
    args = sys.argv[1:]

    if not args or args[0] in ("-h", "--help", "yardim", "help"):
        print_help()
        return

    command = args[0].lower()

    if command == "ogren":
        clear = "--temizle" in args or "--clear" in args
        cmd_ogren(clear=clear)
    elif command == "sor":
        q = " ".join(args[1:]).strip() or None
        cmd_sor(q)
    elif command == "sohbet":
        cmd_sohbet()
    elif command == "serve":
        from web.app import run
        from config import WEB_PORT
        import socket
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
        console.print(f"\n[bold green]Web arayüzü başlatılıyor...[/bold green]")
        console.print(f"  Bilgisayarınızdan: [link=http://127.0.0.1:{WEB_PORT}]http://127.0.0.1:{WEB_PORT}[/link]")
        console.print(f"  Aynı ağdan:        [link=http://{local_ip}:{WEB_PORT}]http://{local_ip}:{WEB_PORT}[/link]")
        console.print("[dim]Durdurmak için Ctrl+C[/dim]\n")
        run()
    elif command in ("serve-public", "public"):
        from web.app import run
        from web.tunnel import run_public_server

        console.print("\n[bold green]İnternet üzerinden erişim açılıyor...[/bold green]")
        console.print("[dim]İlk seferde cloudflared indirilebilir (~20 MB)[/dim]\n")
        run_public_server(run)
    else:
        console.print(f"[red]Bilinmeyen komut:[/red] {command}")
        print_help()


if __name__ == "__main__":
    main()
