
export interface CitationMetadata {
  title?: string;
  source?: string;
  source_version?: string | null;
  type?: string;
  chunk_index?: number;
  cosine_score?: number;
  rrf_score?: number;
  rerank_score?: number;
  [key: string]: unknown;
}

export interface ChunkCitation {
  chunk_id: string;
  document_id: string;
  score: number;
  content_snippet: string;
  metadata: CitationMetadata;
}

export interface SourceMetadata {
  title: string;
  source: string;
  source_version: string | null;
  type: "occupation";
  chunk_index: number;
}

export interface SourceChunkResponse {
  chunk_id: string;
  document_id: string;
  content: string;
  metadata: SourceMetadata;
}
