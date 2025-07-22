# What Should I Play?

Sorteia jogos da sua biblioteca Steam baseado no tempo de jogo e conquistas.

## Configuração

1. Obtenha sua [Steam API Key](https://steamcommunity.com/dev/apikey)
2. Encontre seu [Steam ID](https://steamid.io/)
3. Configure as variáveis de ambiente:

```bash
export STEAM_API_KEY="sua_chave_aqui"
export STEAM_ID="seu_steam_id_aqui"
```

## Uso

```bash
pip install requests
python what_should_i_play.py
```

O script sorteia um jogo de cada categoria:
- **Nunca jogados** (0h)
- **Pouco jogados** (<2h) 
- **Muito jogados com conquistas** (>2h)
