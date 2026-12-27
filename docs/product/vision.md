# Vision

- **Purpose:** Why quality-gate exists and what it should achieve
- **Status:** Current
- **Date:** 2026-12-27

## Problem

Several projects are built with agents, and the owner does not review the code line by line. The same measurable rules have to hold everywhere. Copied checks drift apart, and every improvement costs one manual change per project.

## Goals

- The same checks and thresholds block the merge in every project.
- An improvement is made once and reaches every project as a pull request.
- The local check gives the same result as CI.

## Scope

- Checks a tool can decide, their thresholds and the versions of the tools.

## Non-goals

- Judging design or readability: that stays with review sessions.
- Checks of a single project, such as its evaluation, Terraform or website rules.
- A service: the gate runs in the CI of the projects.
