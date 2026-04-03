# 9. Data Flow Diagram

## 9.1 Context Level DFD

```mermaid
flowchart LR
    A[Student] --> B[Commands]
    B --> C[StudyPlanner]
    C --> D[Schedules]

    C --> E[GeminiAPI]
    E --> C
    C --> F[(MongoDB)]
    F --> C
```

The context level diagram shows the system's external boundaries and primary data flows. Students provide natural language commands or direct actions through the browser interface. The Study Planner core processes these inputs, coordinating with the Gemini API for AI-powered scheduling and reminder generation. MongoDB stores all persistent data including subjects, schedules, sessions, and reminders. Formatted schedules and notifications flow back to the student through the dashboard interface.

---

## 9.2 User Authentication Flow

```mermaid
flowchart LR
    A[LoginForm] --> B[AuthRouter]
    B --> C[ValidateCreds]
    C --> D[QueryUser]

    D --> E[(Users)]
    E --> F[VerifyHash]
    F --> G[GenToken]
    G --> H[Response]
```

The authentication flow traces credential processing from form submission to token generation. Login credentials pass through the auth router to validation middleware which checks email format and password presence. The system queries the users collection to retrieve stored password hashes. Bcrypt verification compares submitted passwords against stored hashes. Upon successful validation, the JWT generator creates a signed token containing the user ID and expiration timestamp, returning it for subsequent authenticated requests.

---

## 9.3 Schedule Generation Flow

```mermaid
flowchart LR
    A[GenerateReq] --> B[Scheduler]
    B --> C[GetSubjects]
    C --> D[GetExams]

    D --> E[GetPatterns]
    E --> F[CreateSlots]
    F --> G[SaveSchedule]
    G --> H[Response]
```

The schedule generation flow shows the Scheduler Agent's workflow for creating optimized timetables. The generation request activates the agent, which retrieves user subjects with priorities and exam dates. Exam proximity analysis identifies urgent deadlines. Pattern analysis fetches productivity data to identify optimal scheduling windows. Time slot creation allocates sessions based on priority scoring and productivity patterns. The completed schedule saves to MongoDB and returns to the frontend for display.

---

## 9.4 Natural Language Command Flow

```mermaid
flowchart LR
    A[ChatMsg] --> B[ChatRouter]
    B --> C[DetectIntent]
    C --> D[SelectAgent]

    D --> E[InvokeTool]
    E --> F[ExecuteOp]
    F --> G[FormatResp]
    G --> H[ChatReply]
```

The natural language flow processes conversational commands from users. Chat messages arrive at the router which performs intent detection to categorize the request. Agent selection routes to the Scheduler Agent for scheduling operations or the Reminder Agent for notification-related requests. The selected agent invokes appropriate tools based on the parsed command. Tool execution modifies database records. Response formatting converts operation results into conversational confirmations that return to the chat interface.

---

## 9.5 Session Modification Flow

```mermaid
flowchart LR
    A[ModifyCmd] --> B[ParseIntent]
    B --> C[FindSession]
    C --> D[ValidateTime]

    D --> E[UpdateDoc]
    E --> F[(Sessions)]
    F --> G[Confirm]
    G --> H[Response]
```

The session modification flow handles move, cancel, extend, and swap operations. Modification commands parse to identify the target session and desired change. Session finding uses subject name and date references to locate the specific record. Time validation ensures new times don't conflict with existing sessions. Document update applies the modification to MongoDB. Confirmation generates a natural language response describing the completed action, returning to the user.

---

## 9.6 Reminder Generation Flow

```mermaid
flowchart LR
    A[GenReminders] --> B[ReminderAgent]
    B --> C[GetSessions]
    C --> D[GetExams]

    D --> E[CheckCompliance]
    E --> F[CreateReminders]
    F --> G[(Reminders)]
    G --> H[Confirmation]
```

The reminder generation flow shows how the Reminder Agent creates context-aware notifications. The generation trigger activates the agent, which retrieves upcoming sessions needing reminders. Exam date analysis identifies approaching deadlines requiring alerts. Compliance checking determines if motivational messages are needed based on completion rates. Reminder creation generates appropriate notifications with types, messages, and scheduled delivery times. Records persist to the reminders collection with confirmation returned to the user.

---

## 9.7 Missed Session Detection Flow

```mermaid
flowchart LR
    A[CheckMissed] --> B[QuerySessions]
    B --> C[FilterPast]
    C --> D[MarkMissed]

    D --> E[FindSlot]
    E --> F[Reschedule]
    F --> G[CreateReminder]
    G --> H[Notify]
```

The missed session flow detects and handles sessions that passed without completion. Scheduled checks query sessions collection for records past their end time. Filtering identifies sessions still in scheduled status. Status update marks these as missed. Slot finding identifies available time windows for rescheduling. Reschedule operation creates new session instances at the found times. Reminder creation generates reschedule notifications. The user receives notification of the rescheduled session.

---

## 9.8 Compliance Calculation Flow

```mermaid
flowchart LR
    A[MetricsReq] --> B[GetSessions]
    B --> C[GroupByStatus]
    C --> D[CalcRate]

    D --> E[CalcStreak]
    E --> F[GroupBySubject]
    F --> G[FormatMetrics]
    G --> H[Response]
```

The compliance calculation flow generates study performance statistics. Metrics requests trigger session retrieval for the relevant time period. Status grouping separates completed, missed, and scheduled sessions. Rate calculation divides completed by total to produce compliance percentage. Streak calculation counts consecutive days with at least one completion. Subject grouping aggregates hours studied per topic. Formatted metrics combine into a comprehensive dashboard response.

---

## 9.9 Adaptive Learning Flow

```mermaid
flowchart LR
    A[SessionComplete] --> B[ExtractData]
    B --> C[UpdatePatterns]
    C --> D[CalcRates]

    D --> E[RankHours]
    E --> F[StoreCache]
    F --> G[ApplyNext]
    G --> H[ImprovedSchedule]
```

The adaptive learning flow shows how session outcomes improve future scheduling. Completed session events extract hour, day, subject, and outcome data. Pattern updates incorporate new data points into user-specific statistics. Rate calculation refreshes productivity percentages by hour and day. Hour ranking identifies high, medium, and low productivity windows. Cache storage persists updated patterns. Future schedule generation applies these patterns, prioritizing high-productivity times for important subjects.

---

## 9.10 Subject Management Flow

```mermaid
flowchart LR
    A[SubjectReq] --> B[ValidateData]
    B --> C[CheckDuplicate]
    C --> D[CreateDoc]

    D --> E[(Subjects)]
    E --> F[UpdateGoals]
    F --> G[Confirm]
    G --> H[Response]
```

The subject management flow handles subject creation and updates. Subject requests receive data validation for required fields like name and priority enum values. Duplicate checking prevents multiple subjects with identical names for the same user. Document creation inserts the new subject with weekly hour goals and exam dates. Goal updates recalculate remaining hours needed based on existing study time. Confirmation returns the created subject to the user.

---

## 9.11 Quick Session Add Flow

```mermaid
flowchart LR
    A[QuickAddCmd] --> B[ParseParams]
    B --> C[FindSubject]
    C --> D[CalcTime]

    D --> E[CreateSession]
    E --> F[(Sessions)]
    F --> G[LinkSchedule]
    G --> H[Confirm]
```

The quick session add flow enables fast session creation through natural language. Quick add commands parse to extract subject name, date, start time, and duration. Subject finding locates the matching subject record by name. Time calculation converts hour and minute parameters to datetime objects. Session creation generates the new session document with calculated end time. MongoDB insertion persists the record. Schedule linking associates the session with the current week's schedule.

---

## 9.12 Chat Routing Flow

```mermaid
flowchart LR
    A[ChatMessage] --> B[ExtractKeywords]
    B --> C[ClassifyIntent]
    C --> D[RouteAgent]

    D --> E[Scheduler]
    D --> F[Reminder]
    E --> G[Response]
    F --> G
```

The chat routing flow shows how messages reach appropriate agents. Incoming messages undergo keyword extraction to identify scheduling or reminder terms. Intent classification categorizes the request type. Agent routing directs schedule-related queries to the Scheduler Agent and notification-related queries to the Reminder Agent. Both agents produce natural language responses that merge into the final chat reply sent to the user.

---

## 9.13 Dashboard Data Flow

```mermaid
flowchart LR
    A[PageLoad] --> B[AuthCheck]
    B --> C[FetchSessions]
    C --> D[FetchReminders]

    D --> E[FetchMetrics]
    E --> F[RenderCards]
    F --> G[RenderSchedule]
    G --> H[Display]
```

The dashboard data flow shows frontend initialization on page load. Authentication checking validates the stored JWT token. Session fetching retrieves upcoming study blocks for display. Reminder fetching loads pending notifications. Metrics fetching retrieves compliance statistics and streak data. Card rendering populates metric display components. Schedule rendering draws the weekly calendar view with color-coded sessions. The complete dashboard displays to the user.
