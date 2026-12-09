"""Streamlit panel for the 4-step research pipeline."""
import re
import time
from pathlib import Path

import streamlit as st

from pipeline import run_research_pipeline


def _save_report(folder: Path, result: dict) -> Path:
    slug = re.sub(r"[^\w]+", "_", result["topic"].lower()).strip("_")[:40] or "report"
    path = Path(folder) / f"research_{slug}_{time.strftime('%Y%m%d_%H%M%S')}.md"
    path.write_text(
        f"# {result['topic']}\n\n{result['summary']}\n\n---\n\n"
        f"## Critic Evaluation\n\n{result['evaluation']}\n",
        encoding="utf-8",
    )
    return path


def render_research_panel(fs):
    st.subheader("🔬 Research Lab")
    st.caption("Search → Read → Write → Review")

    with st.form("research_form"):
        topic = st.text_input("Research topic", placeholder="e.g. WebRTC SFU vs MCU")
        start = st.form_submit_button("🚀 Start Research", use_container_width=True)

    if start:
        if not topic.strip():
            st.warning("Pehle topic likho.")
        else:
            st.session_state.pop("research_result", None)
            try:
                with st.spinner("Research chal rahi hai, thoda wait karo..."):
                    output = run_research_pipeline(topic.strip())
                st.session_state.research_result = {"topic": topic.strip(), **output}
            except Exception as e:
                st.error(f"Research fail hui: {e}")

    result = st.session_state.get("research_result")
    if not result:
        return

    st.markdown(f"### Topic: {result['topic']}")
    report_tab, critic_tab = st.tabs(["📄 Report", "🧐 Critic"])
    with report_tab:
        st.markdown(result["summary"])
    with critic_tab:
        st.markdown(result["evaluation"])

    save_col, download_col = st.columns(2)
    if save_col.button("💾 Save to current folder", use_container_width=True):
        path = _save_report(fs.cwd, result)
        st.session_state.research_notice = f"Saved: {path.name} in {fs.get_prompt_path()}"
        st.rerun()
    download_col.download_button(
        "⬇️ Download Report",
        data=result["summary"],
        file_name="research_report.md",
        mime="text/markdown",
        use_container_width=True,
    )
    if "research_notice" in st.session_state:
        st.success(st.session_state.pop("research_notice"))