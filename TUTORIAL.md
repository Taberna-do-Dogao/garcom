# Tutorial do Garçom — TABERNA DO DOGÃO

## Ligar o Garçom (toda vez)
1. Abra a pasta garcom-bot no PC.
2. Botão direito em espaço vazio > Abrir no Terminal.
3. Cole: $env:DISCORD_TOKEN="seu-token-aqui"; py bot.py
4. Se aparecer "Garçom online", pronto. Deixe o terminal aberto.
5. Para desligar: clique no terminal e aperte Ctrl+C.

NUNCA mande o token no chat, em print ou no GitHub. Se vazar: portal > Bot > Reset Token.

## Comandos de todo mundo
- !menu — mostra os comandos
- !ping — testa se ele responde
- !registrar — pega o cargo Cliente da Taberna
- !rank — seu nível e XP
- !top — ranking dos 10 maiores
- @Garçom — ele responde

## Música (entre numa mesa de voz antes)
- !tocar nome da música — toca ou entra na fila
- !tocar link — toca pelo link
- !parar — para e sai da mesa
Precisa do FFmpeg instalado uma vez: winget install Gyan.FFmpeg

## Pontuação
- Cada mensagem dá 15 a 25 XP, no máximo 1 vez por minuto.
- Subiu de nível: aviso no canal subir-de-nível.
- Os pontos ficam salvos no arquivo garcom.db, na pasta do bot. Não apague esse arquivo.

## Moderador
- !limpar 20 — apaga as últimas 20 mensagens do canal
- !expulsar @pessoa motivo — expulsa do servidor

## Problemas comuns
- Bot offline: o terminal fechou ou o PC desligou. Ligue de novo.
- !registrar não entrega cargo: arraste o cargo do Garçom para cima do cargo Cliente da Taberna em Configurações do servidor > Cargos.
- Música não toca: confira FFmpeg instalado e se você está numa mesa de voz.
- Erro de token: token resetado. Copie o novo no portal e ligue com ele.
- Boas-vindas não aparece: confira se o canal se chama bem-vindo e se Server Members Intent está ligado no portal.

## Ligar sem colar token toda vez
1. Copie o arquivo .env.exemplo e renomeie a copia para .env
2. Abra o .env no Bloco de Notas e troque pelo seu token. Salve.
3. Depois e so dar dois cliques em ligar.bat.
O .env fica so no seu PC. Nunca mande esse arquivo para ninguem nem suba no GitHub.

## Referencia de bot de musica
Base de interface: cartao Tocando agora com capa/duracao/pedido por, fila, pular/parar.
Proximos passos possiveis: botoes no cartao (pausar/continuar/pular/parar), volume, repetir, fila visivel, playlist.

## Atualização 17/12/2026
- Respostas de música vão para #logs-musica (criado/recriado automaticamente); comando apagado após 3s.
- !anterior volta, !loop musica/fila/off, !fila playlist inteira, display com Anterior e Loop.
- !assistir link abre Cinema da Taberna sincronizado no site.
- Ficha/classe uma única vez, sem troca.
- Anti-link suspeito automático.
