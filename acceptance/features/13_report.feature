@cap_report
Feature: Self-contained HTML chart reports

  Background:
    Given a fresh project

  Scenario: A complete report is one offline file with every chart and the raw envelopes
    When I run "eshana report --date 1990-05-15 --time 14:30 --tz Asia/Kolkata --lat 28.6139 --lon 77.2090 --name Tester -o chart.html"
    Then it succeeds
    And the file "chart.html" exists
    And the file "chart.html" contains "Jyotish Chakra (Graha-Nakshatra Mandala)"
    And the file "chart.html" contains "South and North Indian"
    And the file "chart.html" contains "vedic.moon.d9"
    And the file "chart.html" contains "vedic.moon.d60"
    And the file "chart.html" contains "Vimśottarī daśā"
    And the file "chart.html" contains "vedic.dasha.yogini"
    And the file "chart.html" contains "vedic.ashtakavarga"
    And the file "chart.html" contains "vedic.kp"
    And the file "chart.html" contains "vedic.yogas"
    And the file "chart.html" contains "Western chart (tropical)"
    And the file "chart.html" contains "Human Design"
    And the file "chart.html" contains "Numerology"
    And the file "chart.html" contains "Provenance"
    And the file "chart.html" contains "eshana-data"
    And the file "chart.html" does not contain "<link"
    And the file "chart.html" does not contain "fetch("
    And the file "chart.html" does not contain "XMLHttpRequest"

  Scenario: An unknown birth time omits what it cannot know and says why
    When I run "eshana report --date 1990-05-15 --tz Asia/Kolkata --lat 28.6139 --lon 77.2090 -o chart.html"
    Then it succeeds
    And the file "chart.html" contains "Not computed"
    And the file "chart.html" contains "ESH-TIME-UNCERTAIN"
    And the file "chart.html" contains "lagna-based values are omitted"

  Scenario: Saved CLI envelopes render without recomputing
    Given I have run "eshana chart vedic --date 1996-12-07 --time 10:34 --tz Asia/Kolkata --lat 13.0878 --lon 80.2785 --divisions 9 --dasha --compact > vedic.json"
    When I run "eshana report --from-json vedic.json --sections overview,chakra,dasha -o out.html"
    Then it succeeds
    And the file "out.html" contains "Vimśottarī daśā"
    And the file "out.html" does not contain "h-western"

  Scenario: A partner adds the pair to the matching page
    When I run "eshana report --date 1990-05-15 --time 14:30 --tz Asia/Kolkata --lat 28.61 --lon 77.21 --partner 1992-08-20,09:15,Asia/Kolkata,19.08,72.88 --reference 2026-11-21T00:00:00Z --transit-days 0 -o pair.html"
    Then it succeeds
    And the file "pair.html" contains "ashtakoota"
    And the file "pair.html" contains "poruthams"
    And the file "pair.html" contains "Matching: who this chart matches"

  Scenario: Every chart says who it matches, across the 108 nakshatra padas
    When I run "eshana report --date 1988-03-07 --time 21:00 --tz Asia/Kolkata --lat 13.08 --lon 80.27 --gender female --reference 2026-11-21T00:00:00Z --transit-days 0 -o scan.html"
    Then it succeeds
    And the file "scan.html" contains "match_scan"
    And the file "scan.html" contains "same_sign_different_nakshatra"

  Scenario: A bad option is refused cleanly
    When I run "eshana report --date 1990-05-15 --time 14:30 --tz Asia/Kolkata --sections horoscope -o x.html"
    Then it fails cleanly
    And the output contains "unknown sections"
    And the file "x.html" does not exist

  Scenario: A skipped local time is refused for the whole report
    When I run "eshana report --date 2024-03-10 --time 02:30 --tz America/New_York --systems vedic -o x.html"
    Then it succeeds
    And the file "x.html" contains "ESH-TIME-NONEXISTENT"

  Scenario: One command: eshana --help lists every command by group, including the studio and the MCP server
    When I run "eshana --help"
    Then it succeeds
    And the output contains each of:
      """
      Charts:
      Time, calendars and events:
      Studio and assistants:
      Setup and reference:
      report
      mcp
      """

  Scenario: A place by name: eshana places finds it, and eshana report --city uses its coordinates and zone
    When I run "eshana places madras --json"
    Then it succeeds
    And the output contains "Chennai, Tamil Nadu, India"
    And the output contains "Asia/Kolkata"
    When I run "eshana report --name Asha --date 1990-05-15 --time 14:30 --city Chennai --country IN --systems vedic --transit-days 0 -o asha.html"
    Then it succeeds
    And the file "asha.html" exists
    And the file "asha.html" contains "Chennai, Tamil Nadu, India"
    And the output contains "place: Chennai, Tamil Nadu, India (13.0878, 80.2785, Asia/Kolkata)"

  Scenario: An ambiguous place is refused with the candidates, never guessed
    When I run "eshana report --date 1990-05-15 --time 14:30 --city Springfield --country US -o x.html"
    Then the exit code is 2
    And the output contains "matches several places"
    And the file "x.html" does not exist

  Scenario: eshana new explains the guided form
    When I run "eshana new --help"
    Then it succeeds
    And the output contains "usage: eshana new"
    And the output contains "--no-browser"

  Scenario: eshana studio explains the local app
    When I run "eshana studio --help"
    Then it succeeds
    And the output contains "usage: eshana studio"
    And the output contains "--library"

  Scenario: The report carries the 3D Human Design page with its notes and overlays
    When I run "eshana report --date 1990-05-15 --time 14:30 --tz Asia/Kolkata --lat 28.6139 --lon 77.2090 --systems human_design --sections overview,human-design-3d -o hd3d.html"
    Then it succeeds
    And the file "hd3d.html" contains ""hd_overlays":{"transit""
    And the file "hd3d.html" contains "human_design.flow@0.1"
    And the file "hd3d.html" contains "eshana.human_design_atlas"

  Scenario: The old eshana-report name still runs, and says where it moved
    When I run "eshana-report --date 1990-05-15 --time 14:30 --tz Asia/Kolkata --lat 28.6139 --lon 77.2090 --systems numerology -o old.html"
    Then it succeeds
    And the file "old.html" exists
    And the output contains "is now `eshana report`"

