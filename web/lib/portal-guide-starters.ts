// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R001
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability)

// The starting choices of the guide, held as content. They follow the choices of the public visitor conversation:
// each one only asks the guide a question, so the guide keeps to navigation and explanation and never acts as a professional.
export const PORTAL_GUIDE_STARTERS = [
  { id: 'interview-agent', label: 'Interview an agent', question: 'How can I interview an agent before I hire one?' },
  {
    id: 'know-agent',
    label: 'Get to know an agent',
    question: 'Tell me about the agents I can employ and what each one does.',
  },
  { id: 'know-waooaw', label: 'Get to know WAOOAW', question: 'What is WAOOAW and how does it work?' },
] as const;
