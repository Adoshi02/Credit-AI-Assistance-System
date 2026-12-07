"""The app's screen. Start it with run.bat, or: streamlit run app.py"""
from pathlib import Path

import anthropic
import openai
import streamlit as st

from credit_assistant import export, financials, llm, parsing

SAMPLES = Path(__file__).parent / "samples"

st.set_page_config(page_title="Credit Underwriting Assistant", layout="wide")
st.title("Credit Underwriting Assistant")
st.caption(
    "Upload a borrower's documents and get a draft summary, credit memo or alert report. "
    "Drafts are for analyst review; the AI assists and doesn't make credit decisions."
)


@st.cache_data(show_spinner="Reading document...")
def read_document(name: str, content: bytes) -> str:
    return parsing.extract_text(name, content)


@st.cache_data
def read_financials(name: str, content: bytes):
    df = financials.load_financials(name, content)
    return df, financials.compute_ratios(df)


with st.sidebar:
    st.header("Your files")
    use_samples = st.toggle("Use the sample files", help="A made-up borrower, for trying the app.")
    if use_samples:
        document_file = ("sample_loan_application.txt", (SAMPLES / "sample_loan_application.txt").read_bytes())
        financials_file = ("sample_financials.csv", (SAMPLES / "sample_financials.csv").read_bytes())
        st.write("Using: sample loan application and sample financials.")
    else:
        uploaded_doc = st.file_uploader(
            "Borrower document (PDF, Word or text)", type=parsing.SUPPORTED_TYPES
        )
        uploaded_fin = st.file_uploader(
            "Financials (CSV or Excel), optional", type=["csv", "xlsx"],
            help="One row per year. See samples/sample_financials.csv for the columns.",
        )
        document_file = (uploaded_doc.name, uploaded_doc.getvalue()) if uploaded_doc else None
        financials_file = (uploaded_fin.name, uploaded_fin.getvalue()) if uploaded_fin else None

if not document_file and not financials_file:
    st.info("Upload a borrower document or financials in the sidebar, or turn on the sample files.")
    st.stop()

document_text, financials_text = "", ""
try:
    if document_file:
        document_text = read_document(*document_file)
        with st.expander(f"Document text ({len(document_text):,} characters)"):
            st.text(document_text[:20000])
    if financials_file:
        reported, ratios = read_financials(*financials_file)
        financials_text = financials.financials_as_text(reported, ratios)
        with st.expander("Financials and calculated ratios", expanded=True):
            st.dataframe(ratios, hide_index=True, use_container_width=True)
            st.caption(" · ".join(f"{k}: {v}" for k, v in financials.RATIO_DEFINITIONS.items()))
except ValueError as error:
    st.error(str(error))
    st.stop()

for tab, output_type in zip(st.tabs(list(llm.OUTPUTS)), llm.OUTPUTS):
    with tab:
        if st.button(f"Generate {output_type.lower()}", key=f"generate-{output_type}", type="primary"):
            with st.spinner("The AI is reading the material. This can take a minute..."):
                try:
                    st.session_state[output_type] = llm.generate(
                        output_type, document_text, financials_text
                    )
                except (anthropic.AuthenticationError, openai.AuthenticationError):
                    st.error("Your API key is wrong. Check the key in the .env file.")
                except openai.RateLimitError:
                    st.error(
                        "You've reached the free usage limit for now. Wait a minute and try "
                        "again; if it still fails, the daily limit is used up until tomorrow."
                    )
                except (anthropic.APIError, openai.APIError, llm.GenerationError) as error:
                    st.error(f"Something went wrong: {error}")

        result = st.session_state.get(output_type)
        if result is None:
            continue
        if result.confidence == "low":
            st.warning(f"Low confidence: {result.confidence_reason}")
        st.markdown(export.to_markdown(result))

        st.divider()
        reviewed = st.checkbox(
            "I have reviewed this draft and checked its sources", key=f"reviewed-{output_type}"
        )
        st.download_button(
            "Download as Word document",
            data=export.to_docx(result, f"{output_type}: {result.borrower_name}"),
            file_name=f"{output_type.lower().replace(' ', '_')}_{result.borrower_name}.docx",
            disabled=not reviewed,
            key=f"download-{output_type}",
        )
        # testing the app.py file
