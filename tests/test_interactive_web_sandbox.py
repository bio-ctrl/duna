from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
HTML_PATH = ROOT / "docs" / "index.html"


def _html() -> str:
    return HTML_PATH.read_text(encoding="utf-8")


def test_interactive_preview_contains_all_four_required_objects():
    source = _html()
    for label in (
        "01 · Fragile Grape",
        "02 · Mini Glass Vial",
        "03 · Hollow Capsule",
        "04 · Weighted 18× Micro-Cube",
    ):
        assert label in source


def test_embodiment_selector_and_storyboard_button_are_present():
    source = _html()
    assert 'data-embodiment="Panda"' in source
    assert 'data-embodiment="SO-101"' in source
    assert 'data-embodiment="UR5e"' in source
    assert "▶ Run Concept State Cycle" in source
    assert "display label only" in source


def test_animation_uses_request_animation_frame_delta_time():
    source = _html()
    assert "function animate(timestamp)" in source
    assert "const dt = Math.max(0, (timestamp - lastTimestamp) / 1000);" in source
    assert "elapsedSeconds = Math.min(SEQUENCE_DURATION_SECONDS, elapsedSeconds + dt);" in source
    assert "requestAnimationFrame(animate);" in source
    assert "t += 0.006" not in source


def test_safety_flags_and_explicit_actuation_lock_are_disclosed():
    source = _html()
    assert "concept_visualization: true" in source
    assert "simulation_only: true" in source
    assert "offline_analysis_only: true" in source
    assert "offline_analysis_only=True" in source
    assert 'name="fure-offline-analysis-only" content="true"' in source
    assert "actuation_authorized: ACTUATION_AUTHORIZED" in source
    assert "const ACTUATION_AUTHORIZED = false;" in source
    assert "ACTUATION_AUTHORIZED = FALSE" in source
    assert 'data-actuation-authorized="false"' in source
    assert "All on-page indices and state changes are illustrative concept states" in source


def test_numeric_indices_and_lifecycle_labels_are_illustrative_not_measured():
    source = _html()
    assert "ILLUSTRATIVE INDEX" in source.upper()
    assert "unitless · not measured" in source
    assert "CURRENT" in source
    assert "STALE" in source
    assert "CURRENT · CONCEPT" in source
    assert "STALE · CONCEPT" in source or '"STALE"' in source
    assert "Measured Slip" not in source
    assert "Grip Force" not in source


def test_historical_receipts_are_separate_and_caveated():
    source = _html()
    footer = source.split('id="historical-evidence"', 1)[1]
    assert "Separate historical evidence receipt" in footer
    assert "0.6707 mm" in footer
    assert "3.1345 mm" in footer
    assert "aggregate calibration gate did NOT pass" in footer
    assert "4 vs. 12" in footer
    assert "not produced by this browser preview" in footer


def test_preview_has_no_robot_or_network_control_interfaces():
    source = _html().split("<script>", 1)[1].split("</script>", 1)[0].lower()
    forbidden = (
        "mujoco", "robosuite", "websocket", "navigator.serial",
        "navigator.usb", "xmlhttprequest", "fetch(", "rclpy",
        "rospy", "ros2", "robot.move", "actuator.command",
    )
    assert all(token not in source for token in forbidden)
    assert re.search(r"\brequestanimationframe\s*\(", source)



def test_both_panels_use_static_articulated_arm_and_parallel_open_claw():
    source = _html()
    assert 'id="left-arm-svg"' in source
    assert 'id="right-arm-svg"' in source
    assert source.count('class="arm-link-outline"') == 4
    assert source.count('class="finger-shell"') == 2
    assert source.count('class="wrist-housing"') == 2
    assert source.count('class="wrist-ring"') == 2
    assert "STATIC ROBOTIC REFERENCE / NO CONTACT" in source
    assert "fixed open claw" in source
    assert "the arm and open claw remain fixed" in source
    assert "crosshair" not in source.lower()
    assert "class=\"orbit\"" not in source


def test_arm_geometry_is_static_while_only_lifecycle_highlight_changes():
    source = _html()
    script = source.split("<script>", 1)[1].split("</script>", 1)[0]
    assert 'rightArm.setAttribute("data-lifecycle", currentName)' in script
    assert 'leftArm.setAttribute("data-lifecycle", "REFERENCE")' in script
    assert "style.transform" not in script
    assert "requestAnimationFrame(animate)" in script
    assert "elapsedSeconds + dt" in script
