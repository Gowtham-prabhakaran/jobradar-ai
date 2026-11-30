// Generated from the Supabase schema (supabase gen types / Supabase MCP), 2026-11-28;
// updated by hand for migrations 0003 (profile.resume_text, is_owner, skill_insights) and 0004
// (profile.matches_seen_at / matches_seen_cutoff, touch_matches_visit, mark_matches_seen) and
// 0005 (search_settings; profile.overrides / overrides_updated_at / embedded_at).
// Regenerate after every migration; keep the `Tables` helper at the bottom.

export type Json = string | number | boolean | null | { [key: string]: Json | undefined } | Json[];

export type Database = {
  __InternalSupabase: {
    PostgrestVersion: "17.1";
  };
  public: {
    Tables: {
      companies: {
        Row: {
          active: boolean;
          board_token: string;
          created_at: string;
          id: string;
          name: string;
          source: string;
        };
        Insert: {
          active?: boolean;
          board_token: string;
          created_at?: string;
          id?: string;
          name: string;
          source: string;
        };
        Update: {
          active?: boolean;
          board_token?: string;
          created_at?: string;
          id?: string;
          name?: string;
          source?: string;
        };
        Relationships: [];
      };
      eval_labels: {
        Row: { created_at: string; human_score: number; job_id: string };
        Insert: { created_at?: string; human_score: number; job_id: string };
        Update: { created_at?: string; human_score?: number; job_id?: string };
        Relationships: [
          {
            foreignKeyName: "eval_labels_job_id_fkey";
            columns: ["job_id"];
            isOneToOne: true;
            referencedRelation: "jobs";
            referencedColumns: ["id"];
          },
        ];
      };
      jobs: {
        Row: {
          company_name: string;
          created_at: string;
          dedupe_hash: string;
          description_text: string;
          embedding: string | null;
          external_id: string;
          first_seen_at: string;
          id: string;
          is_watchlist: boolean;
          location: string;
          normalized: Json | null;
          posted_at: string | null;
          remote: boolean;
          source: string;
          title: string;
          url: string;
        };
        Insert: {
          company_name: string;
          created_at?: string;
          dedupe_hash: string;
          description_text?: string;
          embedding?: string | null;
          external_id: string;
          first_seen_at?: string;
          id?: string;
          is_watchlist?: boolean;
          location?: string;
          normalized?: Json | null;
          posted_at?: string | null;
          remote?: boolean;
          source: string;
          title: string;
          url: string;
        };
        Update: {
          company_name?: string;
          created_at?: string;
          dedupe_hash?: string;
          description_text?: string;
          embedding?: string | null;
          external_id?: string;
          first_seen_at?: string;
          id?: string;
          is_watchlist?: boolean;
          location?: string;
          normalized?: Json | null;
          posted_at?: string | null;
          remote?: boolean;
          source?: string;
          title?: string;
          url?: string;
        };
        Relationships: [];
      };
      matches: {
        Row: {
          created_at: string;
          id: string;
          job_id: string;
          llm_score: number | null;
          notified: boolean;
          prompt_version: string | null;
          reasons: Json | null;
          run_id: string | null;
          status: string;
          vector_score: number;
          verdict: string | null;
        };
        Insert: {
          created_at?: string;
          id?: string;
          job_id: string;
          llm_score?: number | null;
          notified?: boolean;
          prompt_version?: string | null;
          reasons?: Json | null;
          run_id?: string | null;
          status?: string;
          vector_score: number;
          verdict?: string | null;
        };
        Update: {
          created_at?: string;
          id?: string;
          job_id?: string;
          llm_score?: number | null;
          notified?: boolean;
          prompt_version?: string | null;
          reasons?: Json | null;
          run_id?: string | null;
          status?: string;
          vector_score?: number;
          verdict?: string | null;
        };
        Relationships: [
          {
            foreignKeyName: "matches_job_id_fkey";
            columns: ["job_id"];
            isOneToOne: true;
            referencedRelation: "jobs";
            referencedColumns: ["id"];
          },
          {
            foreignKeyName: "matches_run_id_fkey";
            columns: ["run_id"];
            isOneToOne: false;
            referencedRelation: "runs";
            referencedColumns: ["id"];
          },
        ];
      };
      outreach_drafts: {
        Row: {
          channel: string;
          contact_name: string;
          contact_relation: string;
          created_at: string;
          draft: string;
          id: string;
          match_id: string;
        };
        Insert: {
          channel: string;
          contact_name: string;
          contact_relation: string;
          created_at?: string;
          draft: string;
          id?: string;
          match_id: string;
        };
        Update: {
          channel?: string;
          contact_name?: string;
          contact_relation?: string;
          created_at?: string;
          draft?: string;
          id?: string;
          match_id?: string;
        };
        Relationships: [
          {
            foreignKeyName: "outreach_drafts_match_id_fkey";
            columns: ["match_id"];
            isOneToOne: false;
            referencedRelation: "matches";
            referencedColumns: ["id"];
          },
        ];
      };
      profile: {
        Row: {
          embedding: string | null;
          id: string;
          parsed: Json;
          prompt_version: string;
          raw_text_hash: string;
          embedded_at: string | null;
          matches_seen_at: string | null;
          matches_seen_cutoff: string | null;
          overrides: Json;
          overrides_updated_at: string | null;
          resume_text: string | null;
          singleton: boolean;
          summary_text: string;
          updated_at: string;
        };
        Insert: {
          embedding?: string | null;
          id?: string;
          parsed: Json;
          prompt_version: string;
          raw_text_hash: string;
          embedded_at?: string | null;
          matches_seen_at?: string | null;
          matches_seen_cutoff?: string | null;
          overrides?: Json;
          overrides_updated_at?: string | null;
          resume_text?: string | null;
          singleton?: boolean;
          summary_text: string;
          updated_at?: string;
        };
        Update: {
          embedding?: string | null;
          id?: string;
          parsed?: Json;
          prompt_version?: string;
          raw_text_hash?: string;
          embedded_at?: string | null;
          matches_seen_at?: string | null;
          matches_seen_cutoff?: string | null;
          overrides?: Json;
          overrides_updated_at?: string | null;
          resume_text?: string | null;
          singleton?: boolean;
          summary_text?: string;
          updated_at?: string;
        };
        Relationships: [];
      };
      search_settings: {
        Row: {
          aggregator_company_watchlist: string[];
          allowed_locations: string[];
          exclude_title_keywords: string[];
          id: string;
          locations: string[];
          remote_regions: string[];
          search_queries: string[];
          singleton: boolean;
          updated_at: string;
        };
        Insert: {
          aggregator_company_watchlist?: string[];
          allowed_locations?: string[];
          exclude_title_keywords?: string[];
          id?: string;
          locations?: string[];
          remote_regions?: string[];
          search_queries?: string[];
          singleton?: boolean;
          updated_at?: string;
        };
        Update: {
          aggregator_company_watchlist?: string[];
          allowed_locations?: string[];
          exclude_title_keywords?: string[];
          id?: string;
          locations?: string[];
          remote_regions?: string[];
          search_queries?: string[];
          singleton?: boolean;
          updated_at?: string;
        };
        Relationships: [];
      };
      runs: {
        Row: {
          error: string | null;
          finished_at: string | null;
          gemini_calls: number;
          id: string;
          jobs_fetched: number;
          jobs_new: number;
          jobs_reranked: number;
          started_at: string;
          status: string;
        };
        Insert: {
          error?: string | null;
          finished_at?: string | null;
          gemini_calls?: number;
          id?: string;
          jobs_fetched?: number;
          jobs_new?: number;
          jobs_reranked?: number;
          started_at?: string;
          status?: string;
        };
        Update: {
          error?: string | null;
          finished_at?: string | null;
          gemini_calls?: number;
          id?: string;
          jobs_fetched?: number;
          jobs_new?: number;
          jobs_reranked?: number;
          started_at?: string;
          status?: string;
        };
        Relationships: [];
      };
    };
    Views: { [_ in never]: never };
    Functions: {
      insert_new_jobs: { Args: { new_jobs: Json }; Returns: string[] };
      is_owner: { Args: Record<string, never>; Returns: boolean };
      mark_matches_seen: { Args: Record<string, never>; Returns: undefined };
      touch_matches_visit: { Args: { gap?: string }; Returns: string | null };
      skill_insights: {
        Args: { days?: number; min_score?: number };
        Returns: { kind: string; skill: string; matches: number }[];
      };
      match_jobs: {
        Args: { match_count: number; query_embedding: string; since: string };
        Returns: { job_id: string; similarity: number }[];
      };
    };
    Enums: { [_ in never]: never };
    CompositeTypes: { [_ in never]: never };
  };
};

export type Tables<T extends keyof Database["public"]["Tables"]> =
  Database["public"]["Tables"][T]["Row"];
