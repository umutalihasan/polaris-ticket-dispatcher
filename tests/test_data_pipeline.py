import pandas as pd
import pytest
from src.data_pipeline import clean, normalize, validate_splits, ROUTES, PRIORITIES


def sample():
    return pd.DataFrame({'ticket_id':['A','B','C'], 'created_at':['2024-01-01','2024-01-02','2024-01-03'],
                         'subject':['','Subject',''], 'body':[' Test  body ','test body','Other body'],
                         'routing':['engineering']*3,'priority':['critical']*3})


def test_clean_keeps_subject_and_original_id():
    cleaned, removed = clean(sample())
    assert list(cleaned.id)==['B','C'] and list(removed.ticket_id)==['A']
    assert cleaned.priority.eq('critical').all()
    assert cleaned.subject.eq('').sum()==1
    assert normalize(cleaned.text).is_unique


@pytest.mark.parametrize('field,value',[('priority','unknown'),('routing','unknown'),('body','  '),('ticket_id','A')])
def test_bad_data_stops(field,value):
    df=sample();df.loc[1,field]=value
    with pytest.raises(ValueError): clean(df)


def test_conflicting_labels_stop():
    df=sample();df.loc[1,'priority']='low'
    with pytest.raises(ValueError): clean(df)


def test_normalize():
    assert normalize(pd.Series(['  A\tB  '])).iloc[0]=='a b'


def test_actual_splits_when_data_available():
    from src.data_pipeline import DATA, split_data, SEED
    path = DATA/'cleaned.csv'
    if not path.exists():
        pytest.skip('Локальные данные отсутствуют; сначала prepare_data')
    cleaned = pd.read_csv(path, dtype=str, keep_default_na=False)
    parts, _ = split_data(cleaned, SEED)
    validate_splits(parts, len(cleaned))
    for name, part in parts.items():
        saved = pd.read_csv(DATA/f'{name}.csv', dtype=str, keep_default_na=False)
        assert part.id.tolist() == saved.id.tolist()
        assert part.id.is_unique
