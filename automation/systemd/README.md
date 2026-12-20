# systemd user timer (if crontab is unavailable)

```bash
mkdir -p ~/.config/systemd/user
cp automation/systemd/kaggle-quantum-daily.* ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now kaggle-quantum-daily.timer
```

The timer runs twice daily at 06:00 and 18:00 UTC. The pipeline itself guarantees at least two
successful submissions per UTC day (bounded by Kaggle daily limits).
