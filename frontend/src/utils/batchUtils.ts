/**
 * Utility functions for safely extracting and handling batch list data from API responses.
 * Protects against response envelope variations:
 * - Array: `[ ... ]`
 * - Wrapped object: `{ college: { ... }, batches: [ ... ] }`
 * - Envelope wrapper: `{ data: [ ... ] }` or `{ data: { batches: [ ... ] } }`
 */

export interface BatchItem {
  id: number;
  college_id: number;
  college_name?: string;
  college_code?: string;
  batch_code: string;
  name: string;
  assessment_date?: string;
  assessment_types?: string[];
  status?: string;
  is_published?: boolean;
  stats?: Record<string, any>;
  created_at?: string;
}

export function extractBatchList(payload: any): BatchItem[] {
  if (!payload) return [];
  
  // Case 1: Direct array
  if (Array.isArray(payload)) {
    return payload;
  }
  
  // Case 2: Object with batches property
  if (payload && Array.isArray(payload.batches)) {
    return payload.batches;
  }
  
  // Case 3: Nested data property (e.g., res.data or res.data.data)
  if (payload && payload.data) {
    if (Array.isArray(payload.data)) {
      return payload.data;
    }
    if (Array.isArray(payload.data.batches)) {
      return payload.data.batches;
    }
  }

  // Case 4: Any other structure - log warning in development and return empty array
  console.warn('[extractBatchList] Unexpected batch list response format:', payload);
  return [];
}
