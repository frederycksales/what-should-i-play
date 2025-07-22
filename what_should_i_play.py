import requests
import random
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv

# Carrega as variáveis do arquivo .env
load_dotenv()

# Configurações da Steam API
STEAM_API_KEY = os.getenv('STEAM_API_KEY')
STEAM_ID = os.getenv('STEAM_ID')
def get_games_and_playtime():
    """Obtém lista de jogos da biblioteca Steam com tempo jogado"""
    url = "http://api.steampowered.com/IPlayerService/GetOwnedGames/v0001/"
    params = {
        'key': STEAM_API_KEY,
        'steamid': STEAM_ID,
        'include_appinfo': True,
        'include_played_free_games': True,
        'format': 'json'
    }
    
    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        games = data.get('response', {}).get('games', [])
        return games
    except requests.exceptions.JSONDecodeError as e:
        print(f"❌ Erro ao decodificar JSON: {e}")
        return []
    except requests.exceptions.RequestException as e:
        print(f"❌ Erro na requisição à API do Steam: {e}")
        return []
def get_achievements(appid):
    """Obtém número de conquistas desbloqueadas para um jogo específico"""
    url = "http://api.steampowered.com/ISteamUserStats/GetPlayerAchievements/v0001/"
    params = {
        'key': STEAM_API_KEY,
        'steamid': STEAM_ID,
        'appid': appid
    }
    try:
        response = requests.get(url, params=params, timeout=5)  # Timeout reduzido para requisições mais rápidas
        response.raise_for_status()
        data = response.json()
        
        playerstats = data.get('playerstats', {})
        if not playerstats.get('success', False):
            return appid, 0
            
        achievements = playerstats.get('achievements', [])
        unlocked = sum(1 for ach in achievements if ach.get('achieved') == 1)
        return appid, unlocked  # Retorna appid junto com as conquistas para facilitar o mapeamento
    except requests.exceptions.RequestException:
        return appid, 0
    except (KeyError, ValueError):
        return appid, 0

def get_achievements_parallel(appids):
    """Busca conquistas para múltiplos jogos em paralelo usando ThreadPoolExecutor"""
    achievements_dict = {}
    
    # Executa requisições em paralelo com até 10 threads simultâneas
    with ThreadPoolExecutor(max_workers=10) as executor:
        # Submete todas as requisições de uma vez
        future_to_appid = {executor.submit(get_achievements, appid): appid for appid in appids}
        
        # Coleta os resultados conforme ficam prontos
        for future in as_completed(future_to_appid):
            appid, achievements = future.result()
            achievements_dict[appid] = achievements
    
    return achievements_dict
def sortear_jogos(games):
    """Classifica jogos por tempo jogado e sorteia um de cada categoria otimizada com requisições paralelas"""
    nunca_jogados = []
    pouco_jogados = []
    muito_jogados_com_conquistas = []
    
    # Separa jogos que precisam de consulta de conquistas
    games_need_achievements = []
    
    for game in games:
        appid = game['appid']
        name = game['name']
        playtime = game.get('playtime_forever', 0)  # Tempo em minutos
        playtime_h = round(playtime / 60, 2)

        if playtime == 0:
            nunca_jogados.append((name, appid, playtime_h, 0))
        elif playtime < 120:  # Menos de 2 horas
            games_need_achievements.append((game, 'pouco'))
        else:  # Mais de 2 horas
            games_need_achievements.append((game, 'muito'))
    
    # Busca conquistas em paralelo para todos os jogos que precisam
    if games_need_achievements:
        appids = [game[0]['appid'] for game in games_need_achievements]
        achievements_dict = get_achievements_parallel(appids)
        
        # Processa resultados das requisições paralelas
        for game, categoria in games_need_achievements:
            appid = game['appid']
            name = game['name']
            playtime_h = round(game.get('playtime_forever', 0) / 60, 2)
            conquistas = achievements_dict.get(appid, 0)
            
            if categoria == 'pouco':
                pouco_jogados.append((name, appid, playtime_h, conquistas))
            elif categoria == 'muito' and conquistas > 0:
                muito_jogados_com_conquistas.append((name, appid, playtime_h, conquistas))

    # Sorteia um jogo de cada categoria, se disponível
    return {
        'nunca_jogados': random.choice(nunca_jogados) if nunca_jogados else None,
        'pouco_jogados': random.choice(pouco_jogados) if pouco_jogados else None,
        'muito_jogados': random.choice(muito_jogados_com_conquistas) if muito_jogados_com_conquistas else None,
    }
def main():
    # Validação das configurações
    if not STEAM_API_KEY or STEAM_API_KEY == 'YOUR_STEAM_API_KEY':
        print("❌ Erro: STEAM_API_KEY não configurada. Configure a variável de ambiente STEAM_API_KEY.")
        return
    
    if not STEAM_ID or STEAM_ID == 'YOUR_STEAM_ID':
        print("❌ Erro: STEAM_ID não configurado. Configure a variável de ambiente STEAM_ID.")
        return
    
    print("🔄 Acessando sua biblioteca Steam...")
    games = get_games_and_playtime()

    if not games:
        print("⚠ Nenhum jogo encontrado.")
        return

    print(f"🎮 Total de jogos: {len(games)}\n")
    sorteados = sortear_jogos(games)

    print("🎲 Jogo nunca jogado:")
    if sorteados['nunca_jogados']:
        name, _, playtime, ach = sorteados['nunca_jogados']
        print(f"🎮 {name} | ⏱ {playtime}h | 🏆 {ach} conquistas")
    else:
        print("❌ Nenhum encontrado.")

    print("\n⏳ Jogo jogado pouco:")
    if sorteados['pouco_jogados']:
        name, _, playtime, ach = sorteados['pouco_jogados']
        print(f"🎮 {name} | ⏱ {playtime}h | 🏆 {ach} conquistas")
    else:
        print("❌ Nenhum encontrado.")

    print("\n🔥 Jogo muito jogado e com conquistas:")
    if sorteados['muito_jogados']:
        name, _, playtime, ach = sorteados['muito_jogados']
        print(f"🎮 {name} | ⏱ {playtime}h | 🏆 {ach} conquistas")
    else:
        print("❌ Nenhum encontrado.")

if __name__ == "__main__":
    main()