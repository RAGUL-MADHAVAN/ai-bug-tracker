from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer
from presidio_anonymizer import AnonymizerEngine
import re

class LogRedactor:
    def __init__(self):
        # Initialize Presidio engines
        self.analyzer = AnalyzerEngine()
        self.anonymizer = AnonymizerEngine()

        # ----------------------------
        # CUSTOM RECOGNIZERS
        # ----------------------------
        # API Keys and Tokens
        api_key_patterns = [
            Pattern(name="api_key_generic", regex=r"[A-Za-z0-9_\-]{32,}", score=0.8),
            Pattern(name="jwt_token", regex=r"[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+", score=0.9),
            Pattern(name="bearer_token", regex=r"Bearer\s+[A-Za-z0-9\-\._~\+\/]+=*", score=0.9),
        ]

        # Transaction and ID patterns
        transaction_patterns = [
            # Matches: transactionId=TXN_20241120_111730
            Pattern(name="transaction_id", regex=r"transaction[_-]?[iI][dD]\s*[=:]\s*[A-Z0-9_]+", score=0.9),
            # Matches: customerId=CUST_55443
            Pattern(name="customer_id", regex=r"customer[_-]?[iI][dD]\s*[=:]\s*[A-Z0-9_]+", score=0.9),
            # Matches: order_id=ORD_12345
            Pattern(name="order_id", regex=r"order[_-]?[iI][dD]\s*[=:]\s*[A-Z0-9_]+", score=0.9),
            # Matches: payment_id=PAY_7890
            Pattern(name="payment_id", regex=r"payment[_-]?[iI][dD]\s*[=:]\s*[A-Z0-9_]+", score=0.9),
        ]

        # Create recognizers
        api_key_recognizer = PatternRecognizer(
            supported_entity="SENSITIVE_KEY",
            patterns=api_key_patterns
        )

        transaction_recognizer = PatternRecognizer(
            supported_entity="SENSITIVE_ID",
            patterns=transaction_patterns
        )

        # Register all recognizers
        self.analyzer.registry.add_recognizer(api_key_recognizer)
        self.analyzer.registry.add_recognizer(transaction_recognizer)

        # ----------------------------
        # EXTRA REGEX RULES
        # ----------------------------
        self.regex_rules = {
            # File paths
            "PATH": r"(\/[\w\-.]+)+",
            # Timestamps (YYYY-MM-DD HH:MM:SS)
            "TIMESTAMP": r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}",
            # Email addresses
            "EMAIL": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
            # Phone numbers (various formats)
            "PHONE": r"(\+\d{1,3}[-. ]?)?\(?\d{3}\)?[-. ]?\d{3}[-. ]?\d{4}",
            # Credit card numbers
            "CREDIT_CARD": r"\b(?:\d[ -]*?){13,16}\b",
            # IP addresses
            "IP_ADDRESS": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
        }

    def redact(self, text):
        # 1️⃣ PRESIDIO — detect PII entities
        results = self.analyzer.analyze(
            text=text,
            entities=None,  # detect all types
            language="en"
        )

        # 2️⃣ PRESIDIO — anonymize detected entities
        anonymized_text = self.anonymizer.anonymize(
            text=text,
            analyzer_results=results
        ).text

        # 3️⃣ EXTRA REGEX CLEANING (additional patterns)
        for key, pattern in self.regex_rules.items():
            anonymized_text = re.sub(pattern, f"[REDACTED_{key}]", anonymized_text, flags=re.IGNORECASE)

        return anonymized_text