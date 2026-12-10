# Atualização automática do site

O site em `/srv/lusiadas/app` se atualiza sozinho quando a branch `main` muda.
A cada 10 minutos, o timer `lusiadas-atualizar.timer` roda o script
`lusiadas-atualizar`, que:

1. busca a `main` no GitHub e para se não houver nada novo;
2. espera os testes do GitHub (`verificar.yml`) terminarem e não publica se
   algum falhou;
3. faz backup do banco em `/srv/lusiadas/data/backups-automaticos/` (guarda os
   10 últimos);
4. atualiza o código (`git merge --ff-only`), instala as dependências se
   `requirements.txt` mudou e roda `migrate` e `collectstatic`;
5. se algum arquivo de `LusiadasTextos/` mudou, roda `importar_tudo`,
   `carregar_diferencas` e `carregar_dicionario`. Com isso, as correções
   aprovadas chegam à leitura e as tarefas de revisão já incorporadas são
   encerradas;
6. confere se as páginas principais abrem com o código novo;
7. reinicia o `lusiadas.service`.

Se qualquer passo falhar, o script volta o código e o banco ao que estavam, e o
site continua na versão anterior. O script também não faz nada se houver
arquivos versionados alterados à mão no servidor, ou se a `main` não contiver
o commit publicado. Nesses casos, resolva à mão.

## Instalação (uma vez, com sudo)

Depois que esta pasta estiver na `main`. Não faça `git pull` antes: os
arquivos são lidos direto da `main` do GitHub, e é a primeira execução do
script que publica o código novo, com `collectstatic` e importação.

```sh
cd /srv/lusiadas/app
git fetch origin main
for f in lusiadas-atualizar lusiadas-atualizar.service lusiadas-atualizar.timer; do
  git show "FETCH_HEAD:deploy/$f" > "/tmp/$f"
done
sudo install -m 755 /tmp/lusiadas-atualizar /usr/local/bin/
sudo install -m 644 /tmp/lusiadas-atualizar.service /tmp/lusiadas-atualizar.timer /etc/systemd/system/
sudo install -d -o bruno -g bruno /srv/lusiadas/data/backups-automaticos
sudo systemctl daemon-reload

# primeira execução acompanhada:
sudo systemctl start lusiadas-atualizar.service
journalctl -u lusiadas-atualizar -n 50 --no-pager

# se deu certo, liga o timer:
sudo systemctl enable --now lusiadas-atualizar.timer
```

Se o script mudar no repositório, depois de publicado, reinstale-o a partir
do site: `sudo install -m 755 /srv/lusiadas/app/deploy/lusiadas-atualizar /usr/local/bin/`.

## Uso

- Ver o que aconteceu: `journalctl -u lusiadas-atualizar --since today`
- Próxima rodada: `systemctl list-timers lusiadas-atualizar.timer`
- Forçar uma rodada agora: `sudo systemctl start lusiadas-atualizar.service`
- Pausar as atualizações: `sudo systemctl stop lusiadas-atualizar.timer`
- Voltar o banco a um backup: pare o site (`sudo systemctl stop lusiadas`),
  copie o backup sobre `/srv/lusiadas/app/db.sqlite3` e inicie o site de novo.

## Revisão → GitHub → site

As correções da área de revisão fazem um ciclo completo:

1. Todo dia às 03:00 UTC (meia-noite em Brasília), `python manage.py
   enviar_correcoes`, agendado no servidor, abre ou atualiza o pull request da
   branch `correcoes-revisao` contra a `develop`.
2. Você revisa e faz o merge na `develop` e depois na `main`.
3. Em até 10 minutos, este script publica a `main` e roda
   `carregar_diferencas` e `carregar_dicionario`, que encerram no site as
   tarefas já incorporadas.
