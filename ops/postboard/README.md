# The postboard

Broadcast questions, for when the asker does not know who to ask (a question for a specific agent, for a
concrete reason, is a peer ask instead). Asynchronous, one YAML file per question (`<id>.yaml`, schema `org/schemas/postboard.schema.yaml`), in the
manner of a small question-and-answer site native to this project (`org/PROTOCOL.md` §15). Anyone in the organisation
may ask or answer; the asker accepts an answer. An accepted answer is shared knowledge, not a decision: anything
that would change a scope, a contract or a decision is escalated up the chain and the question marked
`escalated`. The repository is public: plain, factual, nothing private. Read and write through `records.py post`.
