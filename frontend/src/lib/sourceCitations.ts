type MarkdownNode = {
  type: string;
  value?: string;
  url?: string;
  children?: MarkdownNode[];
};

export function remarkSourceCitations(options: { count: number }) {
  return (tree: MarkdownNode) => {
    function visit(node: MarkdownNode): void {
      if (!node.children || ["link", "linkReference", "code", "inlineCode", "html", "definition"].includes(node.type)) return;

      node.children = node.children.flatMap((child) => {
        if (child.type !== "text" || typeof child.value !== "string") {
          visit(child);
          return [child];
        }

        const text = child.value;
        const pieces: MarkdownNode[] = [];
        let cursor = 0;

        for (const match of text.matchAll(/\[(?:SOURCE\s+)?([1-9]\d*)\]/gi)) {
          const number = Number(match[1]);
          const index = match.index ?? 0;

          if (number > options.count) continue;

          if (index > cursor) {
            pieces.push({
              type: "text",
              value: text.slice(cursor, index),
            });
          }

          pieces.push({
            type: "link",
            url: `#pathforge-source-${number}`,
            children: [{ type: "text", value: `[${number}]` }],
          });

          cursor = index + match[0].length;
        }

        if (!pieces.length) return [child];

        if (cursor < text.length) {
          pieces.push({
            type: "text",
            value: text.slice(cursor),
          });
        }

        return pieces;
      });
    }

    visit(tree);
  };
}
