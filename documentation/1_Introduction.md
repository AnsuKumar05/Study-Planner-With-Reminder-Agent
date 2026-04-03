# 1. Introduction

## 1.1 Problem Statement

Students consistently struggle to manage their study time effectively across multiple subjects with competing demands. Traditional calendar applications lack academic context—they treat a calculus review session the same as a coffee meeting, ignoring subject priorities, exam proximity, and learning science principles like spaced repetition and cognitive load management. Students often create study schedules that are overly ambitious or poorly distributed, leading to burnout before exams or inadequate coverage of high-priority material. When life disrupts planned sessions, manual rescheduling is tedious and often abandoned, causing gaps in study coverage that compound over time. Generic reminder systems provide no academic context, sending notifications that lack urgency calibration based on upcoming exams or motivation based on recent compliance patterns. The absence of feedback loops means students receive no insight into their study habits, making it difficult to identify productivity patterns or improve scheduling decisions.

## 1.2 Objectives

The Smart Study Planner addresses these challenges through the following objectives:

- **Intelligent Schedule Generation**: Use AI to create optimized study timetables that balance subject priorities, exam dates, and available time slots
- **Adaptive Learning**: Analyze historical session data to identify productivity patterns and schedule sessions during optimal performance windows
- **Natural Language Control**: Enable schedule modifications through conversational commands rather than complex interface navigation
- **Context-Aware Reminders**: Generate notifications calibrated to exam proximity, session importance, and student compliance history
- **Automatic Rescheduling**: Detect missed sessions and automatically reschedule them to available time slots
- **Compliance Tracking**: Monitor study session completion rates, streaks, and per-subject hours to provide actionable feedback
- **Multi-Agent Orchestration**: Coordinate specialized agents for scheduling and reminders with shared tool access
- **Subject Management**: Track subjects with priority levels, weekly hour goals, and exam dates

## 1.3 Scope

The system encompasses the following functional areas:

| Component | Coverage |
|-----------|----------|
| Agents | Scheduler Agent (17 tools), Reminder Agent (8 tools) |
| Schedule Operations | Generate, view, modify (move/cancel/extend/swap), quick-add sessions |
| Session States | Scheduled, completed, missed, rescheduled |
| Reminder Types | Upcoming, start, deadline, motivation, reschedule |
| Subject Attributes | Name, priority (critical/high/medium/low), exam date, weekly hours goal, color |
| Compliance Metrics | Weekly completion rate, study streaks, hours per subject, missed session count |
| Adaptive Features | Productivity patterns by hour/day, optimal time recommendations, optimization suggestions |
| Authentication | JWT-based user login |
| Data Storage | MongoDB with 5 collections |

The application processes schedule requests through natural language or direct API calls. Sessions can be scheduled at any time with minute-level precision, not just on the hour. The system learns from completed and missed session patterns to improve future scheduling recommendations. Real-time calendar synchronization with external services (Google Calendar, Outlook) is outside the current scope, as is multi-user collaborative scheduling. The system focuses on individual student scheduling rather than institutional timetable management.
