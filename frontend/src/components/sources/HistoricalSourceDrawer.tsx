"use client";

import { CareerSheet } from "./SourceDrawer";

export default function HistoricalSourceDrawer(props: { chunkId: string; onClose: () => void }) {
  return <CareerSheet {...props} />;
}
