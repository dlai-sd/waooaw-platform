# RelationshipConversationSkillV1

A skill the customer can name on a conversation message (ADR-059 C.2, C.3). CUSTOMER_ACCEPTED is a skill the customer accepted; TRIAL_ADVISORY_DEFAULT is a derived Trial conversation skill (no tool, advisory actions only) and is never an acceptance.

## Properties

| Name           | Type   |
| -------------- | ------ |
| `skillId`      | string |
| `skillVersion` | string |
| `basis`        | string |

## Example

```typescript
import type { RelationshipConversationSkillV1 } from "";

// TODO: Update the object below with actual values
const example = {
  skillId: null,
  skillVersion: null,
  basis: null,
} satisfies RelationshipConversationSkillV1;

console.log(example);

// Convert the instance to a JSON string
const exampleJSON: string = JSON.stringify(example);
console.log(exampleJSON);

// Parse the JSON string back to an object
const exampleParsed = JSON.parse(
  exampleJSON,
) as RelationshipConversationSkillV1;
console.log(exampleParsed);
```

[[Back to top]](#) [[Back to API list]](../README.md#api-endpoints) [[Back to Model list]](../README.md#models) [[Back to README]](../README.md)
