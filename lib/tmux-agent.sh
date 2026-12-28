# tmux_agent <prefix> <cmd>
# Un agente per sessione tmux, nome <prefix>-<cartella>, -2, -3, ... se la
# base ha già un client attaccato. Una sessione senza client è libera e viene
# riattaccata. Unica fonte per claude, claude-mac, claude-glm, claude-crafthost.
tmux_agent() {
  local base="$1-$(basename "$PWD")" cmd="$2" s n=2 i from to pid f lp shifted=0
  # Il server tmux puo' nascere da un ambiente agente (NO_COLOR=1, FORCE_COLOR=0,
  # TERM=dumb: tutti i pannelli ereditano) e il TUI di Claude esce tutto bianco
  # mentre la statusline resta a colori. Scrubo nel comando del pannello: l'env
  # del client non basta, la sessione copia quello del server.
  cmd="unset NO_COLOR FORCE_COLOR CLICOLOR_DISABLE; $cmd"
  local bus="$HOME/.claude/data/inter-session"
  local nclients
  nclients() { tmux list-clients -t "=$1" 2>/dev/null | wc -l | tr -d ' '; }

  # Base mancante ma -2, -3, ... vivi: compatta verso il basso, così l'agente
  # più vecchio ha sempre il nome pulito. I seat sul bus nascono dal nome della
  # sessione: i listener dei pid rinominati si chiudono e il watchdog li riarma.
  if ! tmux has-session -t "=$base" 2>/dev/null && tmux has-session -t "=$base-2" 2>/dev/null; then
    i=2
    while tmux has-session -t "=$base-$i" 2>/dev/null; do
      from="$base-$i"; to="$base-$((i-1))"; [ "$i" = 2 ] && to="$base"
      if [ -f "$bus/watchdog.sh" ]; then
        for pid in $(tmux list-panes -s -t "=$from" -F '#{pane_pid}' | while read -r pid; do echo "$pid"; pgrep -P "$pid" || true; done); do
          f="$bus/clients/$pid.session"
          [ -f "$f" ] || continue
          lp=$(sed -n 's/.*"listener_pid": \([0-9]*\).*/\1/p' "$f")
          if [ -n "$lp" ] && [ "$lp" != 0 ]; then kill "$lp" 2>/dev/null || true; fi
          rm -f "$f" "$bus/clients/$pid.lock"
          shifted=1
        done
      fi
      tmux rename-session -t "=$from" "$to"
      i=$((i+1))
    done
    if [ "$shifted" = 1 ]; then sleep 1; bash "$bus/watchdog.sh" >/dev/null 2>&1 || true; fi
  fi

  s="$base"
  while tmux has-session -t "=$s" 2>/dev/null && [ "$(nclients "$s")" != 0 ]; do
    s="$base-$n"; n=$((n+1))
  done

  if [ -n "${TMUX:-}" ]; then
    # "tmux new -A" dentro tmux si ferma con "sessions should be nested with
    # care": crea detached e switcha il client.
    tmux has-session -t "=$s" 2>/dev/null || tmux new -d -s "$s" -c "$PWD" "$cmd"
    tmux switch-client -t "=$s"
  else
    tmux new -A -s "$s" -c "$PWD" "$cmd"
  fi
}
