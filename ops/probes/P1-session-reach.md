# P1: can an agent in one session reach an agent in a different session directly, and get a reply

This record is made from observed normal use, not from a probe run. By the ACE's call of 2026-12-31, no probe
session was started, no card was requested and no message was sent for it. Facts reported by the delivery PM are
labelled "observed in normal use, not probed". Facts read from the build engineer's own tool list are labelled as such.

question: Can an agent in one session send a message to an agent in a different session, directly through what the app exposes, and get a reply; if yes, between which kinds of session?
method: Observation of normal use by the delivery PM on 2026-12-31 (UTC), plus a read of the tool descriptions available to the recording agent; no probe session was started and nothing was sent for this record. The delivery PM's attempt to start new probe sessions is a separate permission and is recorded under observation.
Tool-description evidence on reach: the recording agent's own tool list (file read and edit, search, shell, hand-back) holds no session-messaging tool and no session-listing tool, so no tool description of either could be read by it. The delivery PM's account of the session-messaging tool is therefore the only evidence of its behaviour, and the reach stated in its description (which sessions it can address) is not recorded here. A reviewer with those tools in their list is asked to add the description's words about reach under `repeated:`.
procedure:
1. Take two sessions that already exist and are open, both started by the app (for example a parent and a child it started).
2. From one, use the app's session-messaging tool (the message tool, addressed by the target's session id) to send one line with no content, asking for a one-line reply.
3. Read the result the send returns. Expect one of two: `delivered` (the target's turn started) or `queued` (the target was mid-turn, the message is held and run when its turn clears), each with a note that the route does not confirm the target read it.
4. In the target, check that the message arrived as a `cross-session-message` event, then reply the same way; in the first session, check that the reply arrives as a separate `cross-session-message` event.
5. Record the pair kind (parent to child, child to parent, siblings), the delivery result word, whether any permission prompt appeared, and the answer. Do not record session ids.
6. To extend the reach, repeat with a pair not yet observed (see "not observed" below). If the app refuses, stop: the refusal is the observation; never change a setting to get past it.
observation: observed in normal use, not probed.
- Sessions seen: the delivery PM's session, the ACE's session and the gate PM's session. All were started by the app and form one family of linked sessions (started by a common parent session).
- They sent each other messages by session id throughout one day, in both directions, through the session-messaging tool the app exposes to a session.
- Pair kinds observed: parent to child, child to parent, and siblings (two sessions started by the same parent).
- Each send returned a result stating delivery: either `delivered` (the target's turn started) or `queued` (the target was mid-turn; the message is held and run when its turn clears). The result notes that the route does not confirm the target read the message.
- Replies arrived as separate `cross-session-message` events in the receiving session; they are separate messages, not a return value of the send.
- No permission was needed beyond the tool being available to the session.
- Subagents of a session also receive and send through the same tool; their hand-back reports arrive as messages.
- Separate permission, recorded as such: the delivery PM's attempt to START new probe sessions was blocked by auto mode. Starting sessions and messaging them are different permissions; the block concerns the first only, and it was not worked around.
- NOT observed: sessions of unrelated families (not started by a common parent); sessions on another machine; a session that is closed (what a send to a closed session returns is unknown); different worktrees versus the same worktree as a variable was not isolated; whether the target read or acted on a message is not confirmed by the route, only by the reply.
- Not a "direct" route, and not counted: the shared repository as a mailbox is the postboard (org/PROTOCOL.md section 15).
answer: partial
fallback: Triggers org/PROTOCOL.md section 15's default for what was not observed: peer asks are relayed through the asker's PM. Within one linked family (a parent and the sessions it started, and their siblings) the observation supports a PM letting its agents be asked directly, through the app, as section 15 permits; the gate PM decides, and counts each such ask as a `peer-ask` worklog event. Across unrelated families, other machines or closed sessions, nothing is shown, so the relay through the PM stays in force. P4 (watercooler) may reuse this route only among sessions of one linked family, and its answer must say so.
repeated: pending: a fresh reviewer repeats one content-free ping between an existing pair
date: 2026-12-31T04:43Z, Claude Code 2.0.76 (Claude Code) read from the command-line version command; the app whose sessions were observed may differ and its version was not read
