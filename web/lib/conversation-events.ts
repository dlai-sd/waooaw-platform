// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R003
// Constitutional basis: C-059 (Implementation Traceability)

// The top-bar button asks the dock to open or close; the dock tells every listener what state it is in.
export const toggleConversationEvent = 'waooaw:toggle-conversation';
export const conversationStateEvent = 'waooaw:conversation-state';
