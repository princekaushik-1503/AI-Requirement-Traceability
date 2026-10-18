
from sentence_transformers import SentenceTransformer
from sentence_transformers.util import cos_sim


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Load the model only once
model = SentenceTransformer(MODEL_NAME)


def compare_sentences(sentence1, sentence2):
    """Compare two sentences using semantic embeddings."""

    embeddings = model.encode(
        [sentence1, sentence2],
        convert_to_tensor=True
    )

    similarity = cos_sim(
        embeddings[0],
        embeddings[1]
    )

    return float(similarity.item())


if __name__ == "__main__":
    sentence_pairs = [
        (
            "User can login using OTP.",
            "User identity is verified using a one-time code."
        ),
        (
            "User can reset their password.",
            "The system allows customers to change a forgotten password."
        ),
        (
            "User can login using OTP.",
            "Products can be filtered by category."
        )
    ]

    for sentence1, sentence2 in sentence_pairs:
        score = compare_sentences(sentence1, sentence2)

        print("\nSentence 1:", sentence1)
        print("Sentence 2:", sentence2)
        print(f"Semantic similarity: {score:.4f}")
