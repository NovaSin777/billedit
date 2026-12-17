# BillEdit

BillEdit is a small Streamlit app for testing whether PDF text changes are
detected. Use it only with copies of documents you own or are authorized to test.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL shown by Streamlit, upload a PDF, select text to replace,
and download the test output.