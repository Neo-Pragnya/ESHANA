@cap_human_design
Feature: Human Design calculation

  Scenario: The design instant is the 88-degree solar arc, not 88 days
    When I run "eshana human-design --date 1992-05-28 --time 20:05:00 --tz Asia/Kolkata --lat 17.385 --lon 78.487"
    Then it succeeds
    And the JSON output at "kind" equals "human_design"
    And the output matches ""design_arc_deg_achieved": (88\.0|87\.9999)"
    And the output matches ""design_offset_days": (8[5-9]|9[0-2])\."
    And the JSON output at "positions.personality.activations" has at least 13 items
    And the JSON output at "positions.design.activations" has at least 13 items

  Scenario: The BodyGraph is derived and names its rule pack
    When I run "eshana human-design --date 1992-05-28 --time 20:05:00 --tz Asia/Kolkata"
    Then it succeeds
    And the output contains "human_design.basic@0.1"
    And the output contains ""profile""
    And the output contains ""authority""
    And the output contains ""defined_centers""

  Scenario: The IP position is recorded as an assumption
    When I run "eshana human-design --date 1992-05-28 --time 20:05:00 --tz Asia/Kolkata"
    Then the output contains "ADR-009"

  Scenario: An unknown birth time is refused instead of guessed
    When I run "eshana human-design --date 1992-05-28 --tz Asia/Kolkata"
    Then the exit code is 2
    And the output contains "ESH-TIME-UNCERTAIN"

  Scenario: Human Design uses the tropical zodiac only
    When I run "eshana human-design --date 1992-05-28 --time 20:05 --tz Asia/Kolkata --zodiac sidereal --ayanamsha lahiri"
    Then the exit code is 2
    And the output contains "ESH-CONFIG"

  Scenario: The structure of a chart is derived: islands, open centres, bridges and motor routes
    When I run "eshana human-design --utc 2000-01-01T12:00:00Z"
    Then it succeeds
    And the output contains "human_design.flow@0.1"
    And the output contains ""motor_routes""
    And the output contains ""joins_islands""
    And the output matches ""definition": "split""

  Scenario: A whole chart agrees with an independent reference computation
    When I run "eshana --compact human-design --utc 2000-01-01T12:00:00Z"
    Then it succeeds
    And the output matches ""channels":\["10-34","13-33","27-50","30-41"\]"
    And the output matches ""type":"manifesting_generator""
    And the output matches ""profile":"1/4""

  Scenario: A connection chart says how two people share each channel
    When I run "eshana human-design-overlay --a 2000-01-01,12:00,UTC --b 1992-05-28,20:05,Asia/Kolkata"
    Then it succeeds
    And the JSON output at "kind" equals "human_design_overlay"
    And the JSON output at "mode" equals "connection"
    And the output contains ""electromagnetic""
    And the output contains ""defined_by""

  Scenario: A transit overlay says which channels the sky completes
    When I run "eshana human-design-overlay --a 2000-01-01,12:00,UTC --transit 2000-01-14T12:00:00Z"
    Then it succeeds
    And the JSON output at "mode" equals "transit"
    And the JSON output at "positions.transit.activations" has at least 13 items
    And the output contains ""islands_joined""

  Scenario: An overlay with nothing to lay over is refused
    When I run "eshana human-design-overlay --a 2000-01-01,12:00,UTC"
    Then the exit code is 2
    And the output contains "ESH-INPUT"
