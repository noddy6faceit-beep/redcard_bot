import os
import requests
import asyncio
from telegram.ext import ApplicationBuilder, CommandHandler

# ===== CONFIG =====
TELEGRAM_TOKEN = os.environ['TELEGRAM_TOKEN']
CHAT_ID = int(os.environ['CHAT_ID'])     # ex: -1001234567890
API_FOOTBALL_KEY = os.environ['API_FOOTBALL_KEY']

BASE_URL = 'https://v3.football.api-sports.io'
HEADERS = {'x-apisports-key': API_FOOTBALL_KEY}

# Para não repetir notificações durante a execução
notificados = set()

async def start(update, context):
    await update.message.reply_text("Bot de cartões vermelhos iniciado!")

def is_red(detail: str) -> bool:
    if not detail:
        return False
    d = detail.lower()
    return ("red" in d) or ("second yellow" in d)

async def verificar_cartoes(bot):
    try:
        resp = requests.get(
            f"{BASE_URL}/fixtures?live=all&timezone=Europe/Lisbon",
            headers=HEADERS,
            timeout=20
        )
        resp.raise_for_status()
        data = resp.json().get('response', [])
        print(f"[LOG] Jogos ao vivo: {len(data)}")

        for jogo in data:
            fixture_id = jogo['fixture']['id']
            home_team = jogo['teams']['home']['name']
            away_team = jogo['teams']['away']['name']
            home_goals = jogo['goals']['home']
            away_goals = jogo['goals']['away']

            eventos = jogo.get('events', []) or []
            for ev in eventos:
                if ev.get('type') == 'Card' and is_red(ev.get('detail', '')):
                    minuto = (ev.get('time') or {}).get('elapsed') or 0
                    extra  = (ev.get('time') or {}).get('extra') or 0
                    team_id = (ev.get('team') or {}).get('id') or 'team'
                    player = (ev.get('player') or {})
                    player_id = player.get('id')
                    player_name = player.get('name') or 'desconhecido'

                    pid = player_id if player_id is not None else player_name
                    evento_id = f"{fixture_id}_{team_id}_{minuto}+{extra}_{pid}_RED"

                    if evento_id not in notificados:
                        notificados.add(evento_id)
                        msg = (
                            "🔴 CARTÃO VERMELHO!\n"
                            f"Jogo: {home_team} {home_goals} x {away_goals} {away_team}\n"
                            f"Minuto: {minuto}'\n"
                            f"Jogador: {player_name}\n"
                            f"Detalhe: {ev.get('detail')}"
                        )
                        print(f"[LOG] Notificando: {evento_id}")
                        try:
                            await bot.send_message(chat_id=CHAT_ID, text=msg)
                        except Exception as e:
                            print(f"[ERRO] Telegram send_message: {e}")

    except requests.exceptions.RequestException as e:
        print(f"[ERRO] HTTP/API: {e}")
    except Exception as e:
        print(f"[ERRO] verificar_cartoes: {e}")

async def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    bot = app.bot
    print("[LOG] Bot iniciado! Verificando cartões a cada 15 minutos (≈96 req/dia).")

    # Verificação imediata ao arrancar
    await verificar_cartoes(bot)

    # Loop: 15 minutos
    while True:
        await asyncio.sleep(900)
        await verificar_cartoes(bot)

if __name__ == '__main__':
    asyncio.run(main())
