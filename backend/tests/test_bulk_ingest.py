from pathlib import Path
import pytest
from app.ingest_bulk import ingest_folder

def test_bulk_ingest_txt_md_and_dedup(tmp_path):
    (tmp_path / "asthma_guide.txt").write_text(
        "Asthma is a long term condition where airways become narrow and breathing becomes difficult. "
        "Wheezing, coughing at night and chest tightness are common signs. Inhalers are commonly used "
        "under clinician guidance. This is a synthetic test document for ingestion testing only.", encoding="utf-8")
    (tmp_path / "bukhaar_guide.md").write_text(
        "# Bukhaar guide\n\nTez bukhaar mein aaram aur pani peena madad karta hai. "
        "Agar bukhaar zyada din rahe to doctor ko dikhayen. Ye synthetic test document hai sirf ingestion test ke liye.", encoding="utf-8")
    report = ingest_folder(tmp_path, "Bulk Test Source", "Synthetic test", approved=True, synthetic=True)
    assert len(report["added"]) == 2
    assert report["total_chunks"] >= 2
    again = ingest_folder(tmp_path, "Bulk Test Source", "Synthetic test", approved=True, synthetic=True)
    assert len(again["added"]) == 0
    assert len(again["skipped_duplicate"]) == 2

def test_bulk_ingest_requires_approval(tmp_path):
    with pytest.raises(SystemExit):
        ingest_folder(tmp_path, "Unapproved Source", "", approved=False)
