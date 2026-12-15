export function createChatRequestBody() {
  return {
    locale: "en" as const,
    messages: [
      {
        id: "u1",
        role: "user" as const,
        parts: [{ type: "text" as const, text: "Hello" }],
      },
    ],
    chatId: "11111111-1111-4111-8111-111111111111",
  };
}
