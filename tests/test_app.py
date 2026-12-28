"""Test survey menus, displayed metrics, group filters and stale snapshot protection."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1] / "app"))
import data
from streamlit.testing.v1 import AppTest

def main():
    root=Path(__file__).parent
    results=[]
    app=AppTest.from_file(str(root.parent/"app/app.py"),default_timeout=30).run()
    assert not app.exception,app.exception
    assert app.metric[0].value=="100"
    assert app.metric[1].value=="62.0%"
    for key in data.NAMES:
        app.selectbox(key="source").set_value(key).run()
        for page in ["Overview","Academic & social","Environment & lifestyle","Data & pipeline","Sources & limits"]:
            app.radio(key="page").set_value(page).run()
            assert not app.exception, (key,page,app.exception)
            if page=="Overview":
                assert app.metric[0].value==f"{data.PANELS[key]:,}"
            for box in list(app.selectbox):
                if box.key in ("academic_question","lifestyle_question"):
                    for choice in box.options:
                        app.selectbox(key=box.key).set_value(choice).run()
                        assert not app.exception,(key,choice,app.exception)
            results.append({"survey":key,"page":page,"pass":True})
    for key,field in [("C","C08"),("D","D05")]:
        app.selectbox(key="source").set_value(key).run()
        app.radio(key="page").set_value("Academic & social").run()
        app.selectbox(key="academic_question").set_value("Study year").run()
        app.multiselect(key="group_"+field).set_value(["2"]).run()
        assert len(app.dataframe[0].value)==1
        assert app.dataframe[0].value.iloc[0]["Group"]=="2"
        app.multiselect(key="group_"+field).set_value([]).run()
        assert not app.exception and any("Select at least" in e.value for e in app.info)
    old=data.ROOT
    with tempfile.TemporaryDirectory() as tmp:
        replacement=Path(tmp)
        (replacement/".runtime/phase5").mkdir(parents=True)
        (replacement/".runtime/phase5/CURRENT").write_text("changed")
        data.ROOT=replacement
        try:
            data.load()
        except ValueError as error:
            assert "advanced" in str(error)
        else:raise AssertionError("Stale analysis accepted")
        finally:data.ROOT=old
    (root/"test-results.json").write_text(json.dumps({"tested_pages":results,"academic_filters":True,"empty_groups":True,"stale_snapshot_rejected":True},indent=2))
    print("PASS: 20 survey pages, all question menus, academic filters, empty selections and stale snapshot guard.")

if __name__=="__main__":
    main()

