"""Запуск практикумов 5-6 из корня репозитория."""
import pandas as pd
from src.data_pipeline import run_quality, run_split, plot_eda


def main():
    quality, cleaned = run_quality()
    splits, meta = run_split(cleaned)
    plot_eda(pd.concat([splits['train'], splits['validation']], ignore_index=True))
    print('Исходных:', quality['rows'], 'после очистки:', quality['clean_rows'])
    print('Выборки:', meta['sizes'])


if __name__ == '__main__':
    main()
