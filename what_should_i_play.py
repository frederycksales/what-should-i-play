import os
import random
from dataclasses import dataclass
from typing import Optional, List
import requests
import re
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def carregar_lista_ignorados(filepath: str = os.path.join(BASE_DIR, "ignore_list.txt")) -> set:
    """Carrega AppIDs de um arquivo de texto para ignorar no sorteio."""
    if not os.path.exists(filepath):
        # Cria o arquivo vazio se não existir para facilitar o uso futuro
        open(filepath, 'w').close()
        return set()
    
    ignorados = set()
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            
            # Busca especificamente pelo padrão [ID: 12345] na linha
            match = re.search(r'\[ID:\s*(\d+)\]', line)
            if match:
                ignorados.add(int(match.group(1)))
            # Fallback para caso exista apenas o número na linha
            elif line.isdigit():
                ignorados.add(int(line))
                
    return ignorados

@dataclass
class Game:
    appid: int
    name: str
    playtime_forever: int
    achievements: int = 0

    @property
    def playtime_h(self) -> float:
        return round(self.playtime_forever / 60, 2)


class SteamAPI:
    def __init__(self, api_key: str, steam_id: str):
        self.session = requests.Session()
        self.session.params = {
            'key': api_key,
            'steamid': steam_id,
            'format': 'json'
        }

    def get_games(self) -> List[Game]:
        url = "http://api.steampowered.com/IPlayerService/GetOwnedGames/v0001/"
        params = {
            'include_appinfo': True,
            'include_played_free_games': True,
        }
        
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            games_data = data.get('response', {}).get('games', [])
            return [
                Game(
                    appid=g['appid'], 
                    name=g.get('name', f"App {g['appid']}"), 
                    playtime_forever=g.get('playtime_forever', 0)
                ) for g in games_data
            ]
        except (requests.RequestException, KeyError, ValueError) as e:
            print(f"❌ Erro ao buscar biblioteca de jogos: {e}")
            return []

    def get_achievements_count(self, appid: int) -> int:
        url = "http://api.steampowered.com/ISteamUserStats/GetPlayerAchievements/v0001/"
        try:
            response = self.session.get(url, params={'appid': appid}, timeout=5)
            response.raise_for_status()
            data = response.json()
            
            playerstats = data.get('playerstats', {})
            if not playerstats.get('success', False):
                return 0
                
            achievements = playerstats.get('achievements', [])
            return sum(1 for ach in achievements if ach.get('achieved') == 1)
        except (requests.RequestException, KeyError, ValueError):
            return 0


def sortear_nunca(lista: List[Game]) -> Optional[Game]:
    return random.choice(lista) if lista else None


def sortear_pouco(api: SteamAPI, lista: List[Game]) -> Optional[Game]:
    if not lista:
        return None
    jogo = random.choice(lista)
    jogo.achievements = api.get_achievements_count(jogo.appid)
    return jogo


def sortear_muito(api: SteamAPI, lista: List[Game]) -> Optional[Game]:
    if not lista:
        return None
    random.shuffle(lista)
    for jogo in lista:
        qtd_conquistas = api.get_achievements_count(jogo.appid)
        if qtd_conquistas > 0:
            jogo.achievements = qtd_conquistas
            return jogo
    return None


def limpar_tela():
    os.system('cls' if os.name == 'nt' else 'clear')


def exibir_sorteados(sorteados: dict):
    limpar_tela()
    categorias = [
        ("🎲 Jogo nunca jogado:", sorteados['nunca']),
        ("⏳ Jogo jogado pouco (menos de 5h):", sorteados['pouco']),
        ("🔥 Jogo muito jogado (mais de 30h) e com conquistas:", sorteados['muito'])
    ]

    for titulo, jogo in categorias:
        print(titulo)
        if jogo:
            print(f"   🎮 {jogo.name} [ID: {jogo.appid}] | ⏱ {jogo.playtime_h}h | 🏆 {jogo.achievements} conquistas\n")
        else:
            print("   ❌ Nenhum encontrado.\n")


def main():
    load_dotenv(os.path.join(BASE_DIR, ".env"))
    load_dotenv()
    api_key = os.getenv('STEAM_API_KEY')
    steam_id = os.getenv('STEAM_ID')

    if not api_key or api_key == 'YOUR_STEAM_API_KEY':
        print("❌ Erro: STEAM_API_KEY não configurada no ambiente.")
        return
    
    if not steam_id or steam_id == 'YOUR_STEAM_ID':
        print("❌ Erro: STEAM_ID não configurado no ambiente.")
        return

    api = SteamAPI(api_key, steam_id)

    print("🔄 Acessando sua biblioteca Steam (isso ocorre apenas uma vez)...")
    games = api.get_games()

    if not games:
        print("⚠ Nenhum jogo encontrado ou falha na API.")
        return

    # Carrega a lista de exclusão e filtra a biblioteca
    ignore_set = carregar_lista_ignorados()
    if ignore_set:
        games = [g for g in games if g.appid not in ignore_set]
        print(f"🚫 {len(ignore_set)} AppID(s) ignorado(s) conforme ignore_list.txt.")

    # Cache das listas em memória
    nunca_jogados = [g for g in games if g.playtime_forever == 0]
    pouco_jogados = [g for g in games if 0 < g.playtime_forever < 300]
    muito_jogados = [g for g in games if g.playtime_forever >= 1800]

    sorteados = {
        'nunca': sortear_nunca(nunca_jogados),
        'pouco': sortear_pouco(api, pouco_jogados),
        'muito': sortear_muito(api, muito_jogados)
    }

    while True:
        exibir_sorteados(sorteados)
        
        print("--- MENU ---")
        print("1. Rerolar todos")
        print("2. Rerolar 'Nunca jogado'")
        print("3. Rerolar 'Pouco jogado'")
        print("4. Rerolar 'Muito jogado'")
        print("0. Encerrar")
        
        try:
            opcao = input("\nEscolha uma opção: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nEncerrando...")
            break
        
        if opcao == '0':
            limpar_tela()
            break
        elif opcao == '1':
            sorteados['nunca'] = sortear_nunca(nunca_jogados)
            sorteados['pouco'] = sortear_pouco(api, pouco_jogados)
            sorteados['muito'] = sortear_muito(api, muito_jogados)
        elif opcao == '2':
            sorteados['nunca'] = sortear_nunca(nunca_jogados)
        elif opcao == '3':
            sorteados['pouco'] = sortear_pouco(api, pouco_jogados)
        elif opcao == '4':
            sorteados['muito'] = sortear_muito(api, muito_jogados)

if __name__ == "__main__":
    main()