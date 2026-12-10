import nltk
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import paired_cosine_distances
from typing import List, Dict
import json
import os
nltk.download('punkt', quiet=True)
nltk.download('punkt_tab', quiet=True)
from datetime import datetime

from .CTIDocumentExtractor import CTIDocumentExtractor


class CTISemanticChunker:
    def __init__(self, model_name: str = 'all-MiniLM-L6-v2', similarity_threshold: float = 0.35, overlap_sentences: int = 1, min_sentences: int = 5, device: str = 'cpu', batch_size: int = 32):
        self.encoder = SentenceTransformer(model_name, device=device)
        self.similarity_threshold = similarity_threshold
        self.overlap = overlap_sentences
        self.min_sentences = min_sentences
        self.batch_size = batch_size

    def _tokenize_sentences(self, text: str) -> List[str]:
        return nltk.sent_tokenize(" ".join(text.split()))

    def chunk_report(self, text: str, source_filename: str) -> List[Dict[str, any]]:
        sentences = self._tokenize_sentences(text)

        if not sentences:
            return []

        if len(sentences) <= self.min_sentences:
            return [{"source": source_filename, "chunk_id": 0, "text": " ".join(sentences), "sentence_count": len(sentences)}]

        embeddings = self.encoder.encode(sentences, batch_size=self.batch_size, show_progress_bar=False, convert_to_numpy=True)
        distances = paired_cosine_distances(embeddings[:-1], embeddings[1:])
        sim_scores = 1.0 - distances

        boundaries = []
        last_boundary = 0

        for i, sim in enumerate(sim_scores):
            if sim < self.similarity_threshold:
                if (i + 1) - last_boundary >= self.min_sentences:
                    boundaries.append(i + 1)
                    last_boundary = i + 1

        if boundaries and (len(sentences) - boundaries[-1]) < self.min_sentences:
            if len(boundaries) > 1 or boundaries[0] >= self.min_sentences:
                boundaries.pop()

        boundaries.append(len(sentences))

        chunks = []
        start_idx = 0

        for chunk_id, end_idx in enumerate(boundaries):
            chunk_sentences = sentences[start_idx:end_idx]
            chunks.append({
                "source": source_filename,
                "chunk_id": chunk_id,
                "text": " ".join(chunk_sentences),
                "sentence_count": len(chunk_sentences)
            })

            start_idx = max(start_idx + 1, end_idx - self.overlap)
            if start_idx >= end_idx:
                start_idx = end_idx

        return chunks


def run_batch_pipeline(directory_path: str):
    print(f"--- Démarrage du traitement par lot sur : {directory_path} ---")

    extractor = CTIDocumentExtractor(remove_non_ascii=True, hide_sensitive=True, margin_tolerance=0.08)

    chunker = CTISemanticChunker(model_name='all-MiniLM-L6-v2', similarity_threshold=0.35, overlap_sentences=1, device='cpu')

    all_corpus_chunks = []

    for filename in os.listdir(directory_path):
        file_path = os.path.join(directory_path, filename)

        if not os.path.isfile(file_path):
            continue

        print(f"Treatment of : {filename}...")

        clean_text = extractor.extract_file(file_path)
        if not clean_text:
            continue

        # Chunking
        file_chunks = chunker.chunk_report(clean_text, source_filename=filename)
        all_corpus_chunks.extend(file_chunks)

    print(f"\nPhase 1 completed ! Total : {len(all_corpus_chunks)} chunks extracted from the folder.")
    return all_corpus_chunks

def save_chunks_to_json(chunks_data: list, output_dir: str):
    if not chunks_data:
        print("No chunk to save.")
        return None

    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"corpus_chunks_{timestamp}.json"
    filepath = os.path.join(output_dir, filename)

    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(chunks_data, f, ensure_ascii=False, indent=4)

        print(f"\n[Succes] The {len(chunks_data)} chunks have been exported to :\n-> {filepath}")
        return filepath
    except Exception as e:
        print(f"\n[Error] Impossible to save JSON file : {e}")
        return None


if __name__ == "__main__":
    # Enter here your root folder path
    dossier_source = "C:\\Users\\cleme\\IdeaProjects\\TemporalEntityRelationExtractionPipeline\\Main\\InputData"

    # Enter here your output folder path
    dossier_sortie = "C:\\Users\\cleme\\IdeaProjects\\TemporalEntityRelationExtractionPipeline\\Main\\OutputChunks"


    os.makedirs(dossier_source, exist_ok=True)


    print(f"Pipeline started on folder : {dossier_source}")
    resultats_batch = run_batch_pipeline(dossier_source)


    if resultats_batch:
        save_chunks_to_json(resultats_batch, dossier_sortie)