# Google Colab Setup Guide (Experimental AgriChat — Mode B)

AgriMitra AI keeps **all heavyweight AI dependencies off your 8GB RAM laptop**.

1. Download `notebooks/AgriMitra_Colab.ipynb` (also available from **Settings → Download Colab Notebook** or **Crop Doctor → Colab Notebook**).
2. Open https://colab.research.google.com/ and upload `AgriMitra_Colab.ipynb`.
3. Select **Runtime → Change runtime type → Hardware accelerator: T4 GPU** (availability varies on free tier).
4. Optional: If prompted for Hugging Face authentication, store `HF_TOKEN` in Colab's **Secrets** pane (key icon on left sidebar) instead of hardcoding it.
5. Run cells top-to-bottom:
   - GPU detection chooses `FP16` (T4) or `BF16` (Ampere+) automatically.
   - Applies **4-bit NF4 quantization** via `bitsandbytes` when VRAM < 22 GB.
   - Upload a crop/leaf photo and enter your question in the clearly marked interactive cells.
6. Download the generated `agrichat_result.json`.
7. Open **AgriMitra AI → Crop Doctor → Import AgriChat JSON** and load `agrichat_result.json`.

## Policy Compliance Notes
- Google Colab Free Tier prohibits artificial keep-alives, idle timeout bypasses, automated clicking, account rotation, unauthorized tunnels (`ngrok`/proxies), and persistent web hosting.
- AgriMitra AI runs on `localhost` (`127.0.0.1:8000`), which a remote Colab runtime cannot directly reach.
- Therefore **Mode B (manual JSON export/import)** is the supported compliant workflow. Mode A (Gemini/Groq APIs) runs anytime without Colab.
