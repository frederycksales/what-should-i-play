import os
import random
from dataclasses import dataclass
from typing import Optional, Dict, List
import requests
from dotenv import load_dotenv

@dataclass
class Game:
    appid: int
    name: str
    playtime_forever: int
    achievements: int = 0

    @property
    def playtime_h(self) -> float:
        """Retorna o tempo de jogo formatado em horas."""
        return round(self.playtime_forever / 60, 2)


class SteamAPI:
    """Encapsula a comunicação com a API da Steam usando Session para reaproveitamento de conexões."""
    
    def __init__(self, api_key: str, steam_id: str):
        self.session = requests.Session()
        self.session.params = {
            'key': api_key,
            'steamid': steam_id,
            'format': 'json'
        }

    def get_games(self) -> List[Game]:
        """Obtém a lista completa de jogos."""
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
                    name=g['name'], 
                    playtime_forever=g.get('playtime_forever', 0)
                ) for g in games_data
            ]
        except (requests.RequestException, ValueError) as e:
            print(f"❌ Erro ao buscar biblioteca de jogos: {e}")
            return []

    def get_achievements_count(self, appid: int) -> int:
        """Obtém a quantidade de conquistas desbloqueadas de um jogo específico."""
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
        except requests.RequestException:
            # Muitos jogos não possuem conquistas, a API retorna 400 nesses casos.
            return 0
        except (KeyError, ValueError):
            return 0


def sortear_jogos(api: SteamAPI, games: List[Game]) -> Dict[str, Optional[Game]]:
    """Sorteia os jogos aplicando Lazy Fetching para as conquistas, economizando requisições."""
    nunca_jogados = [g for g in games if g.playtime_forever == 0]
    pouco_jogados = [g for g in games if 0 < g.playtime_forever < 300]
    muito_jogados = [g for g in games if g.playtime_forever >= 1800]

    resultado = {
        'nunca_jogados': random.choice(nunca_jogados) if nunca_jogados else None,
        'pouco_jogados': None,
        'muito_jogados': None
    }

    # Processa 'pouco_jogados': Sorteia um primeiro, depois busca a conquista. (1 requisição)
    if pouco_jogados:
        jogo_pouco = random.choice(pouco_jogados)
        jogo_pouco.achievements = api.get_achievements_count(jogo_pouco.appid)
        resultado['pouco_jogados'] = jogo_pouco

    # Processa 'muito_jogados': Embaralha e busca conquistas até achar > 0. (Evita varrer a lista inteira)
    if muito_jogados:
        random.shuffle(muito_jogados)
        for jogo in muito_jogados:
            qtd_conquistas = api.get_achievements_count(jogo.appid)
            if qtd_conquistas > 0:
                jogo.achievements = qtd_conquistas
                resultado['muito_jogados'] = jogo
                break

    return resultado


def main():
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

    print("🔄 Acessando sua biblioteca Steam...")
    games = api.get_games()

    if not games:
        print("⚠ Nenhum jogo encontrado ou falha na API.")
        return

    print(f"🎮 Total de jogos: {len(games)}\n")
    sorteados = sortear_jogos(api, games)

    categorias = [
        ("🎲 Jogo nunca jogado:", sorteados['nunca_jogados']),
        ("\n⏳ Jogo jogado pouco (menos de 5h):", sorteados['pouco_jogados']),
        ("\n🔥 Jogo muito jogado (mais de 30h) e com conquistas:", sorteados['muito_jogados'])
    ]

    for titulo, jogo in categorias:
        print(titulo)
        if jogo:
            print(f"🎮 {jogo.name} | ⏱ {jogo.playtime_h}h | 🏆 {jogo.achievements} conquistas")
        else:
            print("❌ Nenhum encontrado.")

if __name__ == "__main__":
    main()