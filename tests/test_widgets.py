"""Tests."""

from streamlit.testing.v1 import AppTest


def test_nothing():
    pass


def _model_form_app():
    from enum import Enum

    from pydantic import BaseModel
    import streamlit as st

    import streambricks as sb

    class Color(Enum):
        RED = "red"
        BLUE = "blue"

    class Settings(BaseModel):
        name: str = "foo"
        count: int = 3
        enabled: bool = True
        color: Color = Color.RED

    result = sb.model_edit(Settings)
    st.session_state["result"] = result


def test_model_edit_renders_fields():
    at = AppTest.from_function(_model_form_app).run()
    assert not at.exception
    assert at.text_input[0].value == "foo"
    assert at.number_input[0].value == 3  # noqa: PLR2004
    assert at.checkbox[0].value is True
    at.text_input[0].input("bar").run()
    at.number_input[0].set_value(5).run()
    result = at.session_state["result"]
    assert result.name == "bar"
    assert result.count == 5  # noqa: PLR2004


def _dataclass_form_app():
    from dataclasses import dataclass

    import streamlit as st

    import streambricks as sb

    @dataclass
    class Point:
        x: int = 1
        label: str = "origin"

    st.session_state["result"] = sb.model_edit(Point(x=2))
    sb.model_display(Point, Point(x=7, label="shown"))


def test_model_edit_supports_dataclasses():
    at = AppTest.from_function(_dataclass_form_app).run()
    assert not at.exception
    assert at.session_state["result"].x == 2  # noqa: PLR2004
    assert "shown" in [t.value for t in at.text]


def _multiselect_app():
    import streamlit as st

    import streambricks as sb

    items = [sb.MultiSelectItem("Apple", 1), sb.MultiSelectItem("Banana", 2)]
    selected = sb.multiselect("Fruits", items, state_key="fruits", default_all=True)
    st.session_state["selected"] = [item.value for item in selected]


def test_multiselect_default_all():
    at = AppTest.from_function(_multiselect_app).run()
    assert not at.exception
    assert at.session_state["selected"] == [1, 2]


def _state_app():
    import streamlit as st

    from tests.state_models import Counter

    state = Counter.get()
    state.value += 1
    st.session_state["counter_value"] = Counter.get().value


def test_state_persists_across_reruns():
    at = AppTest.from_function(_state_app).run()
    assert at.session_state["counter_value"] == 1
    at.run()
    assert at.session_state["counter_value"] == 2  # noqa: PLR2004


def _bind_kwargs_app():
    import streamlit as st

    import streambricks as sb

    def greet(name: str, greeting: str = "Hello") -> str:
        return f"{greeting}, {name}!"

    bound = sb.bind_kwargs_as_widget(greet, kwargs_to_bind=["greeting"])
    st.session_state["out"] = bound("World")


def test_bind_kwargs_as_widget():
    at = AppTest.from_function(_bind_kwargs_app).run()
    assert not at.exception
    assert at.session_state["out"] == "Hello, World!"


def _requires_login_app():
    import streamlit as st

    import streambricks as sb

    @sb.requires_login(unauthorized_handler="Please log in first")
    def page():
        st.write("secret")

    page()


def test_requires_login_without_auth_configured():
    at = AppTest.from_function(_requires_login_app).run()
    assert not at.exception
    assert [e.value for e in at.error] == ["Please log in first"]


def _readonly_collections_app():
    from enum import Enum

    from pydantic import BaseModel

    import streambricks as sb

    class Color(Enum):
        RED = "red"
        BLUE = "blue"

    class Collections(BaseModel):
        tags: list[str] = ["alpha", "beta"]
        items: set[str] = {"one", "two"}
        colors: set[Color] = {Color.RED}

    sb.model_display(Collections, Collections())


def test_model_display_renders_nonempty_sequence_and_set():
    at = AppTest.from_function(_readonly_collections_app).run()
    assert not at.exception
    texts = {t.value for t in at.text}
    assert {"alpha", "beta", "one", "two", "RED"}.issubset(texts)


def _datetime_form_app():
    from datetime import datetime

    from pydantic import BaseModel
    import streamlit as st

    import streambricks as sb

    class Event(BaseModel):
        starts_at: datetime = datetime(2025, 1, 2, 14, 30, 0)

    st.session_state["result"] = sb.model_edit(Event)


def test_model_edit_datetime_field_renders_datetime():
    from datetime import datetime

    at = AppTest.from_function(_datetime_form_app).run()
    assert not at.exception
    assert len(at.date_input) == 1
    assert len(at.time_input) == 1
    starts_at = at.session_state["result"].starts_at
    assert type(starts_at) is datetime
    assert starts_at == datetime(2025, 1, 2, 14, 30, 0)


def _union_form_app():
    from typing import Literal

    from pydantic import BaseModel
    import streamlit as st

    import streambricks as sb

    class UnionModel(BaseModel):
        mode_or_id: Literal["fast", "safe"] | int = 5
        tags_or_label: list[str] | str = "hello"
        opt_tags: list[str] | None = ["a", "b"]
        flag_or_count: int | bool = True

    st.session_state["result"] = sb.model_edit(UnionModel)


def test_model_edit_union_with_literal_and_generics():
    at = AppTest.from_function(_union_form_app).run()
    assert not at.exception
    res = at.session_state["result"]
    assert res.mode_or_id == 5  # noqa: PLR2004
    assert res.tags_or_label == "hello"
    assert res.opt_tags == ["a", "b"]
    assert res.flag_or_count is True


def _sequence_delete_app():
    import streamlit as st

    from streambricks.widgets.sequence import sequence_widget

    res = sequence_widget("Tags", str, value=["apple", "banana", "cherry"], key="tags")
    st.session_state["res"] = list(res)


def test_sequence_widget_delete_removes_selected_item():
    at = AppTest.from_function(_sequence_delete_app).run()
    assert not at.exception
    assert at.session_state["res"] == ["apple", "banana", "cherry"]
    # Button 0 is "Add Item"; button 1 is the delete button for item 0 ("apple")
    at.button[1].click().run()
    assert not at.exception
    assert at.session_state["res"] == ["banana", "cherry"]


def _open_set_delete_app():
    import streamlit as st

    from streambricks.widgets.model_widget.main import render_set_field

    res = render_set_field(key="tags", value={"apple", "banana", "cherry"}, type=set[str])
    st.session_state["res"] = set(res)


def test_open_set_delete_removes_selected_item():
    at = AppTest.from_function(_open_set_delete_app).run()
    assert not at.exception
    initial_order = list(at.session_state["tags_items"])
    # Button 0 is "Add Item"; button 1 is the delete button for item 0
    at.button[1].click().run()
    assert not at.exception
    assert at.session_state["tags_items"] == initial_order[1:]
    assert at.session_state["res"] == set(initial_order[1:])


def _numeric_constraints_app():
    from pydantic import BaseModel, Field

    import streambricks as sb

    class Bounded(BaseModel):
        retries: int = Field(default=3, ge=0, le=10)
        negative: int = Field(default=-5, ge=-10, le=0)
        ratio: float = Field(default=0.5, ge=0.0, le=1.0)

    sb.model_edit(Bounded)


def test_model_edit_respects_numeric_constraints_including_zero():
    at = AppTest.from_function(_numeric_constraints_app).run()
    assert not at.exception
    assert at.number_input[0].min == 0
    assert at.number_input[0].max == 10  # noqa: PLR2004
    assert at.number_input[1].min == -10  # noqa: PLR2004
    assert at.number_input[1].max == 0
    assert at.number_input[2].min == 0.0
    assert at.number_input[2].max == 1.0


def test_default_instance_bool_field_is_false_not_zero():
    from dataclasses import dataclass

    from streambricks.widgets.type_helpers import create_default_instance, get_default_value

    @dataclass
    class Flags:
        enabled: bool
        count: int

    instance = create_default_instance(Flags)
    assert instance.enabled is False
    assert instance.count == 0
    assert get_default_value(bool) is False


def _state_form_app():
    import streamlit as st

    from tests.state_models import Counter

    state = Counter.get()
    state.form()
    st.session_state["counter_value"] = Counter.get().value


def test_state_form_stores_the_edits():
    """`state.form()` (as in the README) keeps what was entered in the stored state.

    Failed before the fix: `form()` returned a new instance and left the stored state
    unchanged, so the edit was lost.
    """
    at = AppTest.from_function(_state_form_app).run()
    assert not at.exception
    assert at.session_state["counter_value"] == 0
    at.number_input[0].set_value(7).run()
    assert at.session_state["counter_value"] == 7  # noqa: PLR2004
    at.run()
    assert at.session_state["counter_value"] == 7  # noqa: PLR2004


def _bind_optional_kwargs_app():
    import streamlit as st

    import streambricks as sb

    def search(query: str, limit: int | None = None, label: str | None = None) -> str:
        return f"{query} {limit!r} {label!r}"

    bound = sb.bind_kwargs_as_widget(search, kwargs_to_bind=["limit", "label"])
    st.session_state["out"] = bound("q")


def test_bind_kwargs_optional_params_defaulting_to_none():
    """`x: int | None = None` can be bound and keeps None as its value.

    Failed before the fix: the Optional was unwrapped to `int`, and building the
    config model with the default None raised a ValidationError.
    """
    at = AppTest.from_function(_bind_optional_kwargs_app).run()
    assert not at.exception
    assert at.session_state["out"] == "q None None"


def _model_selector_no_models_app():
    import streamlit as st
    import tokonomics.model_discovery

    import streambricks as sb

    tokonomics.model_discovery.get_all_models_sync = lambda providers=None: []
    st.session_state["selected"] = sb.model_selector()


def test_model_selector_without_models_returns_none():
    """No models (offline, no API keys, empty provider filter): a notice, not a crash.

    Failed before the fix: IndexError on `available_providers[0]`.
    """
    import tokonomics.model_discovery

    original = tokonomics.model_discovery.get_all_models_sync
    try:
        at = AppTest.from_function(_model_selector_no_models_app).run()
    finally:
        tokonomics.model_discovery.get_all_models_sync = original
    assert not at.exception
    assert at.session_state["selected"] is None
    assert at.warning


def _two_forms_app():
    from pydantic import BaseModel
    import streamlit as st

    import streambricks as sb

    class A(BaseModel):
        name: str = "a"

    class B(BaseModel):
        name: str = "b"

    st.session_state["a"] = sb.model_edit(A, key="first")
    st.session_state["b"] = sb.model_edit(B(), key="second")
    sb.model_display(A, A(), key="first")
    sb.model_display(B, B(), key="second")


def test_forms_with_the_same_field_names_on_one_page():
    """With `key`, two forms whose models share field names can be on one page."""
    at = AppTest.from_function(_two_forms_app).run()
    assert not at.exception
    at.text_input(key="second_name").input("changed").run()
    assert at.session_state["a"].name == "a"
    assert at.session_state["b"].name == "changed"


def _two_bound_functions_app():
    import streamlit as st

    import streambricks as sb

    def first(count: int = 1) -> int:
        return count

    def second(count: int = 2) -> int:
        return count

    one = sb.bind_kwargs_as_widget(first, kwargs_to_bind=["count"])()
    two = sb.bind_kwargs_as_widget(second, kwargs_to_bind=["count"])()
    st.session_state["out"] = (one, two)


def test_bind_kwargs_two_functions_with_the_same_kwarg():
    """Failed before: both forms used the widget key "count" (StreamlitDuplicateElementKey)."""
    at = AppTest.from_function(_two_bound_functions_app).run()
    assert not at.exception
    assert at.session_state["out"] == (1, 2)
