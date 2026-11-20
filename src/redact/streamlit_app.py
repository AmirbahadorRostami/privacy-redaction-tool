"""Render an interactive preview using only the local detector pipeline."""
from pathlib import Path
from uuid import uuid4

import streamlit as st

from redact import pipeline
from redact.laya_runtime import LocalLayaRuntime, quiet_runtime
from redact.policy import load_policy
from redact.scanner import MAX_INPUT_CHARS


DETECTOR_NAMES = {"rules": "Rules", "laya-base": "Base Laya", "qwen": "Qwen3-4B"}
ERROR_MESSAGE = "Analysis failed. Check the selected local detector setup and try again."
ERROR_MESSAGES = {
    "RUNTIME_UNAVAILABLE": "Local model unavailable. Check the installed model and its inventory.",
    "INVALID_RESPONSE": "The selected detector returned an invalid response. Try again.",
}


# Streamlit's text area API has no spellcheck option. Its documented keyed
# CSS class scopes this static script to our prompt field.
PROMPT_PRIVACY_HTML = """
<style>
.st-key-prompt textarea:not([spellcheck="false"]) { visibility: hidden; }
</style>
<script>
(() => {
    const root = document.documentElement;
    if (root.dataset.redactPromptPrivacy) return;
    root.dataset.redactPromptPrivacy = "ready";

    const disableSpellcheck = () => {
        for (const input of root.querySelectorAll('.st-key-prompt textarea:not([spellcheck="false"])')) {
            input.spellcheck = false;
        }
    };
    new MutationObserver(disableSpellcheck).observe(root, {
        childList: true, subtree: true, attributes: true, attributeFilter: ["spellcheck"]
    });
    disableSpellcheck();
})();
</script>
"""


def _clear_preview():
    st.session_state.pop("result", None)
    st.session_state.pop("analysis_error", None)


def _analyze(text, detector_id):
    # SDK diagnostics and exceptions can contain the original prompt or response.
    with quiet_runtime():
        policy = load_policy(Path("config/privacy-policy-v1.0.json"))
        config = pipeline.make_config(detector_id, policy)
        runtime = None
        if detector_id == "laya-base":
            runtime = LocalLayaRuntime(Path("model-assets/laya-english"),
                                       Path("config/local.laya-assets.json"))
        elif detector_id == "qwen":
            from redact.qwen_runtime import LocalQwenRuntime

            runtime = LocalQwenRuntime(Path("model-assets/qwen/Qwen3-4B-Q4_K_M.gguf"),
                                       Path("config/local.qwen-assets.json"))
        try:
            return pipeline.analyze(text, policy, config, detector_id=detector_id,
                                    input_revision=uuid4().hex, runtime=runtime)
        finally:
            if detector_id == "qwen":
                runtime.close()


def main():
    st.set_page_config(page_title="Privacy redaction tool")
    st.title("Privacy redaction tool")
    st.html(PROMPT_PRIVACY_HTML, unsafe_allow_javascript=True)
    detector_id = st.selectbox("Detector", pipeline.DETECTOR_IDS, format_func=DETECTOR_NAMES.__getitem__,
                               key="detector", on_change=_clear_preview)
    text = st.text_area("Original prompt", max_chars=MAX_INPUT_CHARS, key="prompt",
                        on_change=_clear_preview)
    if st.button("Analyze", disabled=not text.strip()):
        _clear_preview()
        try:
            detection, preview = _analyze(text, detector_id)
        except Exception:
            st.session_state.analysis_error = ERROR_MESSAGE
        else:
            if preview.status == "ERROR":
                st.session_state.analysis_error = ERROR_MESSAGES.get(preview.error_code, ERROR_MESSAGE)
            else:
                st.session_state.result = detection, preview

    if "analysis_error" in st.session_state:
        st.error(st.session_state.analysis_error)
    if "result" in st.session_state:
        detection, preview = st.session_state.result
        if preview.status == "REVIEW_REQUIRED":
            st.warning("Review required")
        st.subheader("Proposed text")
        # Prompt-derived values must stay literal, including Markdown, URLs and HTML.
        st.text(preview.rendered_text)
        for finding in detection.findings:
            st.text(f"{finding.action} {finding.category} [{finding.start}, {finding.end})")


if __name__ == "__main__":
    main()
