# Modeli

Dotrenirani modeli nisu u repozitoriju (svaki ima oko 420 MB). Spremljeni su na Google Driveu
(mapa `ai-izjave-colab/modeli/`), 9 mapa iz koraka 10: `distilroberta_recenica_s42..s44`,
`finbert_recenica_s42..s44`, `finbert_prozor_s42..s44`.

Konačni model je `finbert_recenica` (odabran po makro F1 na validaciji). Demo aplikacija
(`app/streamlit_app.py`) očekuje tri mape u ovoj mapi:

```
models/finbert_recenica_s42/   config.json, model.safetensors, tokenizer.json, tokenizer_config.json
models/finbert_recenica_s43/
models/finbert_recenica_s44/
```

Polazni model: ProsusAI/finbert (Hugging Face, licenca CC BY-NC-SA 4.0).
Postavke dotreniranja: notebooks/04_dotreniranje_colab.ipynb.
