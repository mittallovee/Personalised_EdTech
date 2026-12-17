# Running the diagram spike (M12, H-12)

Asks one model to draw 15 made-up physics figures two ways and lets you judge them without knowing which way drew which
([design note](../architecture/m12-design-note.md) §5). It needs no database and no running stack, only your provider key.
It calls the real provider, so it costs money; CI never runs it.

In PowerShell, from `services/api` on an up-to-date `main`:

1. Put the key in this terminal only. A box opens: paste the key as the password, so it is not left in your command history.

```powershell
$env:QBANK_SPIKE_API_KEY = (Get-Credential -UserName key -Message "Paste the API key as the password").GetNetworkCredential().Password
```

2. See what a run could cost. Nothing is called. Take the two prices (US$ per million tokens) from your provider's price page.

```powershell
uv run qbank diagram-spike --provider openai --model <model id> --out C:\spike\run1 --price-in <n> --price-out <n>
```

3. Run it: the same command with `--yes` at the end. Add `--scan <picture>` to use your own hand drawing for the last request
   (a cell and a resistor marked R) instead of the made-up one.
4. Open `judge.html` in the output folder. For every row of `scores.csv`, write `usable` (`yes`, `small` for one small change,
   or `no`) and `wrong` (`yes` if the physics is wrong). Do not open `key.json`, `summary.md` or `raw` first: they say which way drew what.
5. Count the marks. A way passes with at least 9 of the 12 new figures usable.

```powershell
uv run qbank diagram-spike-score --out C:\spike\run1
```

6. Remove the key from the terminal.

```powershell
Remove-Item Env:QBANK_SPIKE_API_KEY
```

`--provider` is `anthropic`, `openai`, `google` or `openrouter`. Use a new, empty folder for each model. The files in `raw` are
what the model wrote, kept as text on purpose: do not rename them to `.svg` or open them in a browser.
