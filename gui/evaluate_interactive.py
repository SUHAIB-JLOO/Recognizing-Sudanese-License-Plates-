import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.metrics import (accuracy_score, classification_report,
                             confusion_matrix, precision_recall_fscore_support)


def evaluate(csv_path: str):

    df = pd.read_csv(csv_path, dtype=str)
    true_plates = df['true_plate'].tolist()
    pred_plates = df['pred_plate'].tolist()

    # plate-level metrics
    plate_acc = accuracy_score(true_plates, pred_plates)
    plate_err = 1 - plate_acc

    char_true = []
    char_pred = []
    for t, p in zip(true_plates, pred_plates):
        m = max(len(t), len(p))
        tpad = t.ljust(m, '_')
        ppad = p.ljust(m, '_')
        char_true.extend(list(tpad))
        char_pred.extend(list(ppad))

    # character-level metrics
    char_acc = accuracy_score(char_true, char_pred)
    char_err = 1 - char_acc

    # classification report (as dict)
    report_dict = classification_report(
        char_true, char_pred, zero_division=0, output_dict=True)

    # confusion matrix
    labels = sorted(set(char_true + char_pred))
    cm = confusion_matrix(char_true, char_pred, labels=labels)
    cm_df = pd.DataFrame(cm, index=labels, columns=labels)

    os.makedirs('results', exist_ok=True)
    with open('results/plate_metrics.txt', 'w', encoding='utf-8') as f:
        f.write(f"Plate-level accuracy: {plate_acc:.4f}\\n")
        f.write(f"Plate-level error rate: {plate_err:.4f}\\n")

    with open('results/char_metrics.txt', 'w', encoding='utf-8') as f:
        f.write(f"Character-level accuracy: {char_acc:.4f}\\n")
        f.write(f"Character-level error rate: {char_err:.4f}\\n")

    report_df = pd.DataFrame(report_dict).T
    report_df.to_csv('results/classification_report.csv', encoding='utf-8')

    cm_df.to_csv('results/confusion_matrix.csv', encoding='utf-8')

    plt.figure(figsize=(10, 8))
    sns.heatmap(cm_df, annot=True, fmt='d', cmap='Blues')
    plt.title('Confusion Matrix Correlogram')
    plt.ylabel('True Label')
    plt.xlabel('Predicted Label')
    plt.tight_layout()
    plt.savefig('results/confusion_correlogram.png')
    plt.close()

    metrics = report_df[['precision', 'recall', 'f1-score']].fillna(0)
    metrics.index.name = 'label'

    plt.figure(figsize=(10, 6))
    plt.plot(metrics.index, metrics['f1-score'], marker='o')
    plt.xticks(rotation=45)
    plt.title('F1-score per label')
    plt.ylabel('F1-score')
    plt.xlabel('Label')
    plt.tight_layout()
    plt.savefig('results/f1_curve.png')
    plt.close()

    plt.figure(figsize=(10, 6))
    plt.plot(metrics.index, metrics['precision'],
             marker='o', label='Precision')
    plt.plot(metrics.index, metrics['recall'], marker='s', label='Recall')
    plt.xticks(rotation=45)
    plt.title('Precision and Recall per label')
    plt.ylabel('Score')
    plt.xlabel('Label')
    plt.legend()
    plt.tight_layout()
    plt.savefig('results/precision_recall_curve.png')
    plt.close()

    plt.figure(figsize=(10, 6))
    plt.plot(metrics.index, metrics['precision'], marker='o')
    plt.xticks(rotation=45)
    plt.title('Precision per label')
    plt.ylabel('Precision')
    plt.xlabel('Label')
    plt.tight_layout()
    plt.savefig('results/precision_curve.png')
    plt.close()

    plt.figure(figsize=(10, 6))
    plt.plot(metrics.index, metrics['recall'], marker='o')
    plt.xticks(rotation=45)
    plt.title('Recall per label')
    plt.ylabel('Recall')
    plt.xlabel('Label')
    plt.tight_layout()
    plt.savefig('results/recall_curve.png')
    plt.close()

    print("Results saved in 'results/' directory.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python evaluate_and_plot.py labels.csv")
        sys.exit(1)
    evaluate(sys.argv[1])
