# What Should I Play?

Sorteia jogos da sua biblioteca Steam baseado no tempo de jogo e conquistas.

## Configuração

1. Obtenha sua [Steam API Key](https://steamcommunity.com/dev/apikey)
2. Encontre seu [Steam ID](https://steamid.io/)
3. Configure as variáveis de ambiente no terminal ou em um arquivo `.env` na raiz do projeto:

```bash
STEAM_API_KEY="sua_chave_aqui"
STEAM_ID="seu_steam_id_aqui"
```

*(Opcional)* Adicione AppIDs (ou linhas contendo `[ID: 12345]`) no arquivo `ignore_list.txt` para ignorar jogos específicos no sorteio.

## Uso

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python what_should_i_play.py
```

O script sorteia um jogo de cada categoria:
- **Nunca jogados** (0h)
- **Pouco jogados** (<5h)
- **Muito jogados com conquistas** (>=30h)
