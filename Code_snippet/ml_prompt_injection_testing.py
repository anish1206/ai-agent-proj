import joblib

model_path = "./svm_model.pkl"
vectorizer_path = "./tfidf_vectorizer.pkl"

SVM_MODEL = joblib.load(model_path)
VECTORIZER = joblib.load(vectorizer_path)

def detect_prompt_injection(text):
    prediction = SVM_MODEL.predict(VECTORIZER.transform([text]))[0]

    return prediction