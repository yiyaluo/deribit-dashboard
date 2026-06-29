import asyncio
import json
import ssl
import certifi
import websockets
from rich.console import Console
from rich.table import Table
from rich.live import Live
from rich.panel import Panel
from rich import box

console = Console()

data = {
    "mark_price": None,
    "index_price": None,
    "best_bid": None,
    "best_bid_amount": None,
    "best_ask": None,
    "best_ask_amount": None,
    "last_trade": None,
}

def build_dashboard():
    table = Table(
        title="BTC Perpetual — Deribit Live Feed",
        box=box.ROUNDED,
        style="cyan",
        title_style="bold cyan",
        min_width=60
    )

    table.add_column("Field", style="bold white", width=20)
    table.add_column("Price", style="bold green", width=20)
    table.add_column("Volume (USD)", style="bold yellow", width=20)

    def fmt_price(val):
        return f"${val:,.2f}" if val is not None else "[yellow]waiting...[/yellow]"

    def fmt_vol(val):
        return f"{val:,.0f}" if val is not None else "[yellow]waiting...[/yellow]"

    table.add_row("Mark Price",  fmt_price(data["mark_price"]),  "")
    table.add_row("Index Price", fmt_price(data["index_price"]), "")
    table.add_row("Best Bid",    fmt_price(data["best_bid"]),    fmt_vol(data["best_bid_amount"]))
    table.add_row("Best Ask",    fmt_price(data["best_ask"]),    fmt_vol(data["best_ask_amount"]))
    table.add_row("Last Trade",  fmt_price(data["last_trade"]),  "")

    return Panel(table, border_style="cyan")


async def connect():
    url = "wss://www.deribit.com/ws/api/v2"
    ssl_context = ssl.create_default_context(cafile=certifi.where())

    async with websockets.connect(url, ssl=ssl_context) as ws:

        await ws.send(json.dumps({
            "jsonrpc": "2.0",
            "method": "public/subscribe",
            "params": {
                "channels": ["ticker.BTC-PERPETUAL.100ms"]
            },
            "id": 1
        }))

        with Live(build_dashboard(), refresh_per_second=10, console=console) as live:
            async for message in ws:
                msg = json.loads(message)

                if "method" not in msg or msg["method"] != "subscription":
                    continue

                channel = msg["params"]["channel"]

                if channel == "ticker.BTC-PERPETUAL.100ms":
                    d = msg["params"]["data"]
                    data["mark_price"]      = d.get("mark_price")
                    data["index_price"]     = d.get("index_price")
                    data["best_bid"]        = d.get("best_bid_price")
                    data["best_bid_amount"] = d.get("best_bid_amount")
                    data["best_ask"]        = d.get("best_ask_price")
                    data["best_ask_amount"] = d.get("best_ask_amount")
                    data["last_trade"]      = d.get("last_price")

                live.update(build_dashboard())


if __name__ == "__main__":
    try:
        asyncio.run(connect())
    except KeyboardInterrupt:
        console.print("\n[cyan]Dashboard closed.[/cyan]")