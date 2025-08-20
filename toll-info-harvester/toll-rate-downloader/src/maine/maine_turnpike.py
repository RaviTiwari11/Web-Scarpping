from app.config import ROOT_DIR
import sys

sys.path.append(str(ROOT_DIR))
import requests
import json
import csv
import numpy as np
import pandas as pd
from itertools import product, permutations
import httpx
import asyncio
import json
import pandas as pd
from tqdm import tqdm
import aiohttp
from utils.common_v2 import transform_data, transform_to_o_d_matrix
from utils.common import combinations_to_dict, make_post_request, make_get_request
from utils.storage import *
from utils.common import make_async_post_request
from bs4 import BeautifulSoup
import random
import warnings

# Filter out all warnings
warnings.filterwarnings("ignore")



def extract_combinations():
    try:
        print("WORKING ON MAINE")
        storage = get_storage(Path(__file__))

        url = "https://www.maineturnpike.com/Traveler-Services/Tolls.aspx"
        response = make_get_request(url)
        html_response = response.text

        soup = BeautifulSoup(html_response, "lxml")

        locations = soup.find(
            "select",
            {"id": "ctl00_plcMain_lt_plcMainContentArea_leftZm_TollCalc_1_ddlStart"},
        )

        values = []
        names = []

        for option in locations.find_all("option"):
            value = option["value"]
            name = option.text.strip()

            values.append(value)
            names.append(name)

        data = {"Value": values, "Name": names}
        loc_df = pd.DataFrame(data)

        filename = f"plazas_maine.csv"

        fp = storage.get_csv_storage_path(filename)
        storage.write_csv(loc_df, filename)
        return fp
    except Exception as e:
        print(f"An error occurred in extract_combinations: {e}")
        return None


def get_combination_generator(loc_df):
    url = "https://www.maineturnpike.com/Traveler-Services/Tolls.aspx"
    response = make_get_request(url)
    html_response = response.text

    soup = BeautifulSoup(html_response, "lxml")

    vehicle_class = soup.find(
        "select",
        {"id": "ctl00_plcMain_lt_plcMainContentArea_leftZm_TollCalc_1_ddlClass"},
    )

    values = []
    names = []

    for option in vehicle_class.find_all("option"):
        value = option["value"]
        name = option.text.strip()

        values.append(value)
        names.append(name)

    data = {"Value": values, "Name": names}
    class_df = pd.DataFrame(data)

    from_loc_ids = loc_df["Value"]

    to_loc_ids = loc_df["Value"]

    vehicle_classes = class_df["Value"]

    element_list = []
    element_keys = []
    key_iterable_dict = {
        "from_loc_ids": from_loc_ids,
        "to_loc_ids": to_loc_ids,
        "vehicle_classes": vehicle_classes,
    }
    keys, iterables = zip(*key_iterable_dict.items())

    op = combinations_to_dict(element_list, element_keys, keys, iterables)
    final = pd.DataFrame(op)

    from_loc_id_to_name = loc_df.set_index("Value")["Name"].to_dict()
    to_loc_id_to_name = loc_df.set_index("Value")["Name"].to_dict()

    final.insert(
        loc=1, column="entry name", value=final["from_loc_ids"].map(from_loc_id_to_name)
    )
    final.insert(
        loc=3, column="exit name", value=final["to_loc_ids"].map(to_loc_id_to_name)
    )

    return final


def get_rates(filename):
    try:
        storage = get_storage(Path(__file__))
        df = storage.read_csv(filename)
        final = get_combination_generator(df)
        return rates_extractor(final, storage)
    except Exception as e:
        print(f"An error occurred in get_rates: {e}")
        return None


def get_random_rates(filename):
    try:
        storage = get_storage(Path(__file__))
        df = storage.read_csv(filename)
        final = get_combination_generator(df)

        num_samples_to_select = round(0.05 * len(final))

        random_indices = random.sample(range(len(final)), num_samples_to_select)
        random_samples_df = final.iloc[random_indices].reset_index(drop=True)
        return rates_extractor(random_samples_df, storage)
    except Exception as e:
        print(f"An error occurred in get_random_rates: {e}")
        return None


def rates_extractor(final,storage):

    value = 'ctl00_plcMain_lt_plcMainContentArea_leftZm_TollCalc_1_CashTotal'

    final['CashTotal'] = None
    final['EZPassTotal'] = None
    final['Trip30to39'] = None
    final['Trip40Plus'] = None

    url = "https://www.maineturnpike.com/Traveler-Services/Tolls.aspx"

    headers = {
            'authority': 'www.maineturnpike.com',
            'accept': '*/*',
            'accept-language': 'en-GB,en-US;q=0.9,en;q=0.8',
            'cache-control': 'no-cache',
            'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'cookie': 'CMSPreferredCulture=en-US; _ga=GA1.1.1610725323.1698846453; CMSCsrfCookie=Qh6njKop1NTUE+LtwizzykefanZo1oaGUEy/b1TW; ASP.NET_SessionId=qq3fhxksjaps3dhb0jxh241y; UrlReferrer=https://www.google.com/; VisitorStatus=21064008992; CMSLandingPageLoaded=true; _ga_ZG4Z908HSH=GS1.1.1704961189.6.1.1704961196.0.0.0; CMSUserPage={"TimeStamp":"2024-01-11T03:12:27.859284-05:00","LastPageDocumentID":42,"LastPageNodeID":42,"Identifier":"8af36e15-01dd-47b1-8ec7-974df84fc2fd"}; CMSPreferredCulture=en-US',
            'origin': 'https://www.maineturnpike.com',
            'referer': 'https://www.maineturnpike.com/Traveler-Services/Tolls.aspx',
            'sec-ch-ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"macOS"',
            'sec-fetch-dest': 'empty',
            'sec-fetch-mode': 'cors',
            'sec-fetch-site': 'same-origin',
            'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'x-microsoftajax': 'Delta=true',
            'x-requested-with': 'XMLHttpRequest'
            }

    async def process_combination(session,i,pbar):
        if final['from_loc_ids'][i] != final['to_loc_ids'][i]:

            # payload = f"ctl00%24manScript=ctl00%24plcMain%24lt%24plcMainContentArea%24leftZm%24TollCalc_1%24UpdatePanel1%7Cctl00%24plcMain%24lt%24plcMainContentArea%24leftZm%24TollCalc_1%24btnCal&__CMSCsrfToken=D0aLqtQfKp%2F23QuAjyTnBFp4rPmLs1Um99tCOexjYl%2BFHj2oT7KZFZzOt6yDOEUPSuJLlee66WO8QHDhS%2BKfGHRhNHE%3D&__EVENTTARGET=&__EVENTARGUMENT=&lng=en-US&__VIEWSTATEGENERATOR=C636727B&__EVENTVALIDATION=Qizkk9AtYdoImkhUS11VWqh%2FQMkH8ii4hxaTuE0%2FmkwrFWcyyTvS6VwZoPicD0kD0VmUsiFYjRncUsBEXsHuVRHv023plTDc5vYRNZU6XPfzvkQr7z4c5Z0ojb%2F60quON7xqZNoMZQmbDdPegTX67QKVyTmw6Nk6PCohVHE4xnTrsL2ul9%2BYe9LtE6u67uF8vNOTOvh%2FaNfejx1RMgxg4vpqlLoxHb2IbO1So9lOWOeLdJ4GjgAYi7yK46EY2FI3amP7OJiZrvceb1o8xaxUjs0DUEmE6EoPhljaW9%2FIoN9fVhiM7XXsniIoyH36h2Vg9y25iqYFUswkxqdWaFnu%2FOsNyfUjxXX%2F63QwE%2BlL1pobPOirMfzqPwEe1gZ7OaIJDnkr9fkxPH%2ByyeLAUEu6Ec6Fo8eY2lonHOf7h6rwAWoOy1aQ2iyeZJUxn2MbOOA7sCv4RghRLlxihoT0TT0nL4usmcA7u0CDqLrVlUJ4nPi0qsvXS4qThi9xEByQCN9vvSshW7ztcfeKdmz98mXqABF%2FV3QHZDQP9tEme8W%2FLyaf7r%2FgjRTJMs07ncsQvGtmdw1Fp2x5PlwiDVmrfxiXejT2rwXjyiGZI7BnBkHzcbpmwL7a54wcbb4o8OFGYwo6LEXoJh3lAH7UkpeFRbKR7AUDAoUHf518y67yhRBLtHkDgy44O1jg9JG%2FBl%2BDmXC4jDsDT%2B0EWu5DGHlFhZHX%2Be8FkA1ATXwpR6JN0H2dcmIUHv0SoVOYflHhM2rLjps5qyKKQy0Q8xQD%2F2p2ZlhjukEoXsVCfaccxB8dbXKxA0vvZArhzIPhUwFUhFFCpZQr9R%2Baa27GwUwWukKsYvSqD0446TX%2BStB4I1oLRYKMpnxlTuAwGdZUTDuu%2FCjLbRT3XsZngScUMZnEFPkMYYnPPnOP87kzfHy3s7WDX%2BTrK4DEKMTKhB8C5eizhCVvUT65gB%2FPbI6QbWxACcDg7dS3pKd%2BiGvcNHN3EJpO0ktH%2Fnnx9EN%2Bnfyts17evW4uKWf3jj0lnpev3SpF4efEcUI6OEvqizgTDr95UcQUgQ%2Bvak%2Fwa5kTVLO6yvZgzqSW7DT1V2bhYwneZJqrGJkmEEBjdK8rhkXsSJhPknh91Iri%2FdmgheZhlL8P22QwK1Q9j2uuopUqCg%3D%3D&k=&ctl00%24plcMain%24lt%24plcMainContentArea%24leftZm%24TollCalc_1%24ddlStart={final['from_loc_ids'][i]}&ctl00%24plcMain%24lt%24plcMainContentArea%24leftZm%24TollCalc_1%24ddlEnd={final['to_loc_ids'][i]}&ctl00%24plcMain%24lt%24plcMainContentArea%24leftZm%24TollCalc_1%24ddlClass={final['vehicle_classes'][i]}&ctl00%24plcMain%24lt%24plcMainContentArea%24leftZm%24TollCalc_1%24txtTrips=&__VIEWSTATE=7TteoU%2BzFzL7a%2FsMrw2wJi5MG5JOvqkaVsWT%2BF16Nrf%2BknfKESKusM23BacVwU5opQrbGGYMHpuW2pQoL0iOhRTD6%2Fyh2W27K3Xs3PbCwYV2mXWrvXND3bZwEU%2B8EtZQXXXRpsv0hE03n9POhfqb0qdPfbPU4i7aIWvyOGj0rxUdGadTyeuDBsGMtSOvHpWqTK1lTsCf5FQRY2vp3X8NRXF3DY1ZW2Lcgcx4lyQ154%2F4E%2BHHwFZF6u6YHb8kgbG4iYRPmmSvcby%2B%2FccEdxxbp9ueiFIFs1mp%2Fj8mkLQf0EcWjm8NEO0uH%2FAO3vacaseafyI3Wr%2BaCfVqam99%2FOVrnpT7xar6Tz4M2ihyeaYI1zdLyckh36tj0pCuF%2BjvkQi6syE%2BxTMT2utA2i4Chwu68MXLaIh4gWJU0EZyBPXoBlXVJtfpPD4L1toSAzO%2BPpxj92BlXKgwKp79%2B%2BikSDj8IUswAihMXWENMLJNkd85PMqGBE00bUHT2T7jw5PkoHSIGivI12xUWqJvZSMwSWhitov%2BaG84j2KFIRwdnh%2BMm9ORGSAGoPPuykNC4Kdjx2NVamQ0bd4t%2B%2B9UlhQEO%2BXckIZiE7ABycwrb43wm6Q9wk4Gkaig3%2Fe2zBwiOGxiiKSGriM%2BxNA2AFq%2B6zkzrujH0qqgnacB7u7%2BmjYvWnhjhj2LqRh0%2F8cIbOcfd0x4qIwr2qWIJi1DiM1pXqTs4YbvJakx802utGuvCbhk7CK8ktZld4ET9f8BxQl6%2BClInkkyYWLks9yQ4jwL7JeQO8%2F%2Frowlzq53D%2FMWQCcfH49u1aa1UlFbOm2YtSomcO%2BRKaSSgseKXA0dtHubJzsfjZh%2FNq7DzhHXQ1p%2B8aLDQg4gg6dvaYJaxpZcfECQhdRed4N9IPnJacJT%2B4h0eoA4Gkw6C1kC97bLqq0aCGE536NimUPdiziq%2B8d9dPn3ghCyMtE15MCU5ez8lSaKHgIpLWZX2deju5bkluVLSJhEQS%2F%2Fa3%2Bxknv1oMmRGESpDt44Te495SZVFulfvl1O7TrP5xcsKcmHlV5b5M79W4XVpJptWkblzoM6X8%2BHETUrtpOKpAp0kviCX5V5%2FoMoVMviUMGdHJAX8Mu8V1bMssafycfWB5AbjcdiUaevPj72hN52i16tvB6S5mvQUVgWICRiEt3U64D8f1UqwMaHxr052Mnozp9sxL6%2FHJEBC%2FHgG80vLas5iG9RTx6l2ZbcmGXf4YmaXI2ltNe6rRu8SnUOe1WBQxfasZiXcZ4tr%2FtGnuIYbf2P2PnhtESdD8tqdGfCjx3iusiP9sbJ%2FKL2yBRwKau4h8%2FbTgoc0elUJx1Sjub9VggX5AUrwL6Fk8GUPOj%2FIUa7Cb5qIaqDHtaRPkBwE4G8nyAXifxIDyAzsDqqML3j0MHVfwaQJ439g2EOebz%2F0jdBqSGw83Ep2J8%2FyLMZA2MNYzl%2FbTDOirlBGhkquOp8BRRKz0mlMTFSqwHU3QQcrkf99c4ty5tkkMttkTIxR5qOVuHJOQOaRMLfoe71LZqcAyxhBZeP1aIxF52x6mTkCGw1u22jd%2BnqUzE60lBtjct12%2FKwtS8H77WhAxXcggc%2FBvcpzv64XCQGPcGa76WfUEHjTyCVkramG%2BwhXAh2aks98lZ5ZtZIMDlbOI1Hu3IDpqFVXovOEqPdcuXuKNaW7nXeZqiTl6RN3ffksQ3NT6RJzwU1FkrV4Yj%2FgJ980myiiYegMNjlHI5Do9Ro6lStav%2BZyCNv7W%2BWf5ZrafziuGrHTPVGY8ACPsd3PMS3NTk1djFTfZqNrcuAot3KCp9kzX15HQOgYjvxsWG8QJ7NxRsEfzUi0tHZNPxFDHDi6okrTox4C%2F6WYeVzsEpX4OoY%2BjblY3UpbCze%2FVGTx2iJ3%2FxdU%2BG9FOylvpJ6xjbvqGmQ57pp4%2BAZbklCAqEaX5qJE7ooi4wsz1m5ov7B%2BxgPZHus9AX%2FZKJEf%2Bu5wbZEAOKzg28R%2BwPpk99UrgRQIU%2BOEBRmdKpqbZ2tlc2kC06WOJOqfsm0g53IjXl3YVRTzYqwnqwLW1q9z1NL82WNUpOcQ3cVbkDhsKtFfGCZu81CBQqtEkJF1L6FKIc8dRkF4sPmbX4PfXizBczUw1avAqfbKma3yy9fp3bshv%2BOqvhC4BmnfLaOASLaljfEi3Ko5cZKC2Z2LNpMbqo5jossZQPU9F23L8lKNgTMOyO7bkFyjQC30hQ1vorqkZVSgrPmmUhaw9i588HkmqsCxz8KTDCy1%2BY7BwqSnGE1qXV5pibh%2F5fDBwENSlHkTsFT7PzQ25PHj2fPyZW1DPKzyD%2FII37zhSckdyRkcPAjGxiOs4qpE2KlJajMI5z2WTDpFIge8kQQFZoIKJwbaPlJuhH%2FssZuv68xdEIn1dpOaxfTx3FccbQLdKyl4F8mufhWzDn7pPDHhuauuFVm033BM2yGoHO5nmLhK3gUpq4%2FQJqaqJ1ZHSPacZouwarqjQonXH%2F752blvlmj0DKkOS0CUI19BX7oDrjVvLjO6tyOoDok6%2BClWE%2F5Q7yGV9N%2F4ZoyLevuI%2B57TrcFtwxFZeySh1%2BLmiIoOtce8158se8UDE0FIjaXsKsAIH93JMD%2B9pLw0SAvh6SbwqDT9yhNMVrwUxfasak7KsJuf%2F8WHvUS4XJch1cZQUFpJgZsjBZMurnghObNyRR8i%2B4MgWLlu5sO8wlGw6oaOr4Ojb0LOHBWQ69Kq%2FDpIBDtap4ZSl7gQmRmLhRJ9A9zOVCcLRCEap1tkHZBSjoSWN84rmWjwSzsYVQAF%2BTsi99r7af2qMZG2AiGKQYvPSVHC%2BRcM0JaLgrxU5zkcLDx02dXsnkKAkNbH8oYCcGb8i1Wpe8u0llkXNtDeI0Skw6D4PcwnSn%2F%2FuDKw7n%2FbGaXL2zed%2BHywSa38DlWP3mbwsqBKlHP6UZdz4Ix44RCCVqTArXSyE6jeq0kBTtc83hsYLKXwSZpaexvxniZ2hnhnVn6r1SzZdPMhgacckfc1Htfb7RC8Mh%2Fiq1%2FMB1Yvd%2B0E%2BkPk0hx7Onl5TIIF2hMjFh5hjvNzTyBPNup3MJuvtLq%2FazXFry3HYBFrqd21IY7Tp7MguPvFs5Z6Sg41Nj4Jy0K0D4i0lAsMKHcKkUHrGUZoDcWuOD4qNKoS84kFCkC4Nt5Ak4gnV76oRLjtA%2BY7VzEn5uIJQPnTueLIFA%2Be3P9WcuKl%2Fp%2FRPyrC7dMvhT%2FRFYQA6iZj1dfT6MohahWP%2FgnqsVs3Rx4mBWwxttlE0456AZT9dU8cJUM%2BSFnQm3QlAUs4fDAJFjd%2BpANvN7wsSEMnkZZGp96R2FgbxZHqQ%2FSpq2mUJ4bWcBeNmkS58a3u5W%2BjHR2INMgEfiGFwy1udCsJ8YphpMIqx1ONnPO08xD1gp0S2gjCIyZ%2FB08IXrY0neHRr0HkS5l2%2FhktDL74IqMzx6S%2FHDAgCKucHqtdi%2BjXoYjkLLwqPB4%2FuLbnjXHxIaWGgxWv0EmmU7m%2BhEy%2B1qUl8P3SDxgKRsHhpEhB7EQURkf5Q1DSQ1bz%2F0KhEbQgsZXFQW6MnpxJRN2N2C%2B%2FFRIL8Ku%2B5DcJ8mUoy5YLunwwldDt%2BgubwVlMpezYeo6zADlu%2Bfmr7NfdhzOt102UKCw5P38BKxe50SnJ9DQRapqQXwQQNpzr%2FrCwLWy%2F0sW1Ov0JQdU5j2DCHZPiZTyLslnrMaVQ2YObbcyHKeARwrd%2FRCQD%2Bg2zzqd9xavUQoE1flR5SHA%2FEpJ3f2XMg1JZA323cYiNbRKWgzscx7XhyMYa6mEIPpYX2IDgNTOruUFBI%2BUqchiO%2B14%2FlN1cDF%2BLOe4Fw3YjCHke84fFIhr6MKTD9CKhppZy4rW09o76QpNpEZM%2FT8BWTI%3D&__ASYNCPOST=true&ctl00%24plcMain%24lt%24plcMainContentArea%24leftZm%24TollCalc_1%24btnCal=Calculate%20Toll"
            payload = f"ctl00%24manScript=ctl00%24plcMain%24lt%24plcMainContentArea%24leftZm%24TollCalc_1%24UpdatePanel1%7Cctl00%24plcMain%24lt%24plcMainContentArea%24leftZm%24TollCalc_1%24btnCal&__CMSCsrfToken=GS6UBIKiS3Z9DPLiK5nEE7Opqobi9n1iA6IbFOL3cKJbSidqxeb%2BxUffsIKAU83tfueHD7LEuWJrP7VudrtguiwwkHg%3D&__EVENTTARGET=&__EVENTARGUMENT=&lng=en-US&__VIEWSTATEGENERATOR=C636727B&__EVENTVALIDATION=akJ2tph7Io5CJ8aH6VGGFYygq7xR21DIAsu0d92iuwhDTzLALsveTaHJol9lrY2GuJI3HbB2VJOfOwYLuEZn%2FbklDW8MiblTIv5%2BW5VpsQiK%2BiEiKqlttPz93928w%2BSY4dJCfrbebYZF42PhDxoy3IzvbizBjrLGGPJ9QzJ3H4yx4k6fb0G8JWGsHaeT1EzHc5A9egSmxvk7j6RZGB7I%2BGtwszhPfpBnsgKzTlLur0tRHnJuvhSET%2BMrC7z97da8G3JIxtIwTK8Xp6iOlrpEhhTbK%2BEMFBaAcsiTyUjiS2EFG7LdAAhjfBB6pmJUWrmsVGC49kcoHJqX0je%2B%2BKId8j00Ssjk%2FjqxQ61bXU%2FWdrdzwHIdJQ2jvtrM79zKqTguUsxncWVfDCjSHyaA2Wj1PgNpMxU1Vs8bmxUCA1N2qmFDeqoO%2BT8UAfzoU2Hd6IYwIC8f59LtNwZ6nhjCyeBHVBsVbMvDTVlVXcaGXMgkpb7nD4inxLSN%2FlNnnbH2swQBFDnp13px1zcTGFm7TnFmVK%2BltTyrBWTyereufIKQ1bc6ojs1r%2BJMUJD6l2xHeUgmyJ6h0LGoLJGa4Be6P566I%2FaTVpU9GtemGCcDDUOJqDnLC5skpIIZILe0SYU4HmMuOYwZ3pjgQjgPtTn0K%2FxaF6p2ftZD3vslOZ7TRjtty%2Fv9R3Fs2zGqs%2F6SIowYvlizXSkbV2hrOyqHQ6ypAtxYOPvIlMRjbNqz%2BbLIFUokVzl46zwwKQlg3vm%2FFK1WgMLJaCOfRyKKFGWRSIwqGFJuf7gnYfcqVqx%2FXhFIDN90WcWEndhfkkTKH2Pstdd%2B3It5gxmNiRxoNHDPqIYFe%2Bbgx1hPRDan%2FQ68tWfxmSmg%2B3aV0ictpuNd0EkkLf0bdZGzcGxZXJirY2d7C3Uw8VvufV6fOjmOVzlQO3Zf5GQYrRwBv1xKnk7fbCx5aOkv55wzJXuRwQD7%2Btwvvx8RgrIVY4Lppfu507msh89cLMcUlLwldFc%2F9HZpK4%2FwR4SzDY%2FkMylb9alEMvbo62dVC%2BVRCFMDXc%2BNlBKI4G1ijzXn8K9AxCIWHtKNat6EqRh%2FBx3zcAFOfZNsUYBDGIpm5YBQjGvVoL6O6waBxk7D0yh20J7a0W2CIA5ckRjjFGKM3W%2FH%2FSxFIw%3D%3D&k=&ctl00%24plcMain%24lt%24plcMainContentArea%24leftZm%24TollCalc_1%24ddlStart={final['from_loc_ids'][i]}&ctl00%24plcMain%24lt%24plcMainContentArea%24leftZm%24TollCalc_1%24ddlEnd={final['to_loc_ids'][i]}&ctl00%24plcMain%24lt%24plcMainContentArea%24leftZm%24TollCalc_1%24ddlClass={final['vehicle_classes'][i]}&ctl00%24plcMain%24lt%24plcMainContentArea%24leftZm%24TollCalc_1%24txtTrips=&__VIEWSTATE=Xc1zGVtkSKnGuYp6hG6GqTULGhE8bR3IkzWTFg%2BaQDSnxOiU%2BbxAwnDRxsNCmMCZ1XTNr%2FpyraOZ%2Bh7IxNgGeMmRU2rd7cuyAvnDpn%2BFjBsMKNzfJZgfjwZ1215t41%2Fpep9XppF8zb71paqyHHytiMPbpqPAWTXzTh4n%2F%2BQ4IAFgYdb1tTrMzlpMDNDgS5x9lVEubl5yE7IJTbOFSGMhTGOhKH6jKMS7EyWHph0U0zuCAC5Xr8jV3nzAk8qc2m%2BDN%2FoM5x1RcPO0pB81UR34zh%2F4oml3RdW2JFYRQxn7QgN7kDO%2BzWJYaC2ifNlQh6cDWeREokmFTG8bZv6kwa23B%2BgfPR5M0HVCkCZv6xAsUYAukL7dnXwaB%2FJo2N6%2FiaTEiIVQscRH0NuHS2p5bC%2FmKuZYnbn0u5NAH1FHChRCxOMazqz2GQIp6JPefKHv8g72YeEeMKqPYiJh4npkScQU4Lxa1VfaDMtGOULEbuIfYWk8PZNQ0idLQv2%2FV%2F5dYoO6bEBFaJcFbd7m05f9T8A9xDQ16ogv5lbkM%2F%2FfjbgEvSTWdCAnlPyqbxKaMW%2FU%2FisWb4Hyotdn6pCyz0nVp%2FcqbyiRcq8bqDq0QnyoeCd%2B6CFwMcR7ABGwBCG4RnQ9tIuaXZyqmiD%2FkOotI9V28CUMmVtzX51FlAG2k8X7fTzAyLoLvNCj2TjyqH9ufMwUsceyoYg9OJW%2FHxnig2B8v2Bq2BRvt%2BqAePgptCig%2BHAvhwz4eOkVCmXDwNWGN%2FOdxUH0%2F4t%2BacgSRqlmL5sHBKA50VdPeJARsh9z6zKqnraiNqpuLsi%2BWNDNW%2Bf7T%2BGKt5doT7u8G2B4nk5oDTNWnWmPxoAEYFNtK9K2TVg%2B3qqMCB%2B2PI33l6U%2BZz8ytsIGD0g9w4FYREmzPHrZZLNnz3KIJ1CKD42lyL0By4IH9ai1%2B7Ebjfa3d5vAMF81NKLY2cGDfe27RhWF3TQhvhhr06ucgBH%2F0tkZtWrEmX59yELPr%2FwyqBChlOdytylCf9h2zjD0frEBg9ZxoZe8lQ9Pbdli3GEFZSzILtt%2BydjK1rIgB2a0CVRnhOIJtTTWrfqRpUCwDCVIvAL0bZHJjLPMBU0ZEvrSMsUaVYLlNzata%2FUYVs4YisosPO7RGOzvH4w0uPtXGpywSRwuSbgLJTrCD7rsJhWPrvhUc8UF%2Brb%2B0m4zJ5iEbRuva3zM40V2GfET1H2E1NK%2BVnFqTzmA3CtW6KyeSQteblXVSIZ%2FiBr%2Fz0ASc3vV30v8S3582AB9tNWYHz77%2B5dvZAujX0hnawszTQqN7tMicQQjBGTIva%2BmHwBDQx2MOBk5LUMtYGwocLOhlyV4MPh4kfxh4wHwOEbgWwRwo%2FUWe0wCI8geZTI7R%2BEaYylKkU9CmcoemRzAoTMAXQR0HFbYw2yEPAwnChJN45nUOCX4yXrqejakK1tyEEt%2FLHGkrQ1mS4sLC6O0s1v%2FICKCNHZUNL%2Bhox%2FbWrbQ%2FighgIEvtr4aC5jKrG44O2XFhcxY9AIOugDA19EdtySFJyMTLhWjSSQmQ0miFjsDBKmK8qNvJ%2FmYGHWALIn%2FLOdwrhI1y6GP%2Fl73CAgkGLTrwLuus4FqN7%2B3720ELbdAgxUBnEkoX3wrLfLBKKfmoyZZoL%2BN0mF%2FF6qz1n7C80HHiMWFSnes3ZLqIiAETsCZiuuzDcrsXpMRjh2O4gu1572DRt51EhGBwJl64I129jstr%2FzpMJGHZ7Uu5cvH7FdaTVB5ON2vGS0D84dUforCB%2BXt0Guz0wXSHHtEswhcEquFGI1dJ6PBW%2FCRiBNW613K35Z4UHY2aGDnYd7E3GmW3XkUz%2BA7pXuQ%2FzGISLgxhDKFR3r9jtRmXBaoP%2BrjZyQBIO1rgHN%2FEh4VZz7WXlkkjm7mqqMVTS0shkiKfLp%2FwNJMicZclLhM6DkwfDa8cbGSvSE6NQJj0y0cG6csJ8%2B8rlEtIbHyKnwHsdOvITT%2BIioifF3G50Be%2FPfxNy%2B06a0Xub3Z0URrPN%2FveKGGv9uLe1kMWkBc%2FjhpKKywfz21WxcB4V4frPSCAT5j2Fn%2FiwrbINzZ5LX%2B0vQt%2BGbWj9gXfkDoAAD3NGPYpRjFGBiFKTv92cqeY72XXNoUWHd6qDhBwB4qe5ZqlSiA97QDWp2odJdZ0mDtoX3L%2FiN61HXdOAd4MGl0RsNBm2vgMIU6XOnmIiwIVqdTk0RDvOiitlXzgSfak%2Bv1pNYJFRBRBw5VVbn5Z32zCL%2FY5zAZprOfSidHXsnm8L9nG3%2BJPliTR0lL4ZocwJMGwJRA%2F5dH87ZEREST16pg9iNO8cVSoAV6EggImFBx2lABlT7RpGxDbohVnZRIu7Ffm7Hz65l77JpEnS7guwtnXxLkKG7wh4cOg4aesHWxsw9YCAMgZMRvz6IhEhVDOixEHP4bwDuN5gZeJDMWkG7R06NhBXhC%2FG4q3oLG4d72rhUNquq9omMi70kHUixjcu36j2MIG74Axg%2BWi%2BbJT0pt6sXnkBzlPs7KAvs72rDac6ro5cG6q7X6mQEsuu6YPyIr39kI984bw7GZUxvLReezUWDwAhEDeY3pwY0prNzSbgbjI%2BTWRsZBgq6BQyg7%2BKUTUnLlopujPZmuYJPuWggt9bykrHTEkG0WmH00etUsipOUIrbos5h04IhMDe3t3kX65RY%2FFjZXAnW3HJRb%2B2jN9N8RFSGaK%2Fd2Cno1EHab23ZursakBpplecR4d%2Fs5ZXfPJQW%2BiMlsodzLY4aN1cm0SrvRGyafU6tJR8%2FO3HvRWeU6uw9wYsBeZvoJ4u7y0ZgZRWNRMDXrzvPWz3oT5%2Bl6D7Gih0xOc0fvdC6nuRk1d%2BHEDtMTm4DLvkuRGdtN7Jg2bwkRQtIKAHFiqKa5KAUbsQ57FusPCRqEQoAo2ZObMXB3jnigsrjbl8BT5%2FoYKkATXDe%2BZy%2BSR1bq1fPVjPoAJB%2FwbBUKkBnw070um8ik8iWCPYstXsWze9zDVbQK%2BMnzriF%2BeN7K3qadf0mS4BqbypsO5JRvpEcw266u%2B6k24XiiMMTEIP5NheNfhjWa1WEkwXcuaTi1QLns7xgRbLvHOTleoV1gNeb2efY4p6P7TAg8k8F7vuyCJglzWGpvmnpr7mFcqaQ3XSd%2F1AqxwGcXBgMMOe7dlqHgs%2BYGBfSTV0h%2F6O6%2BU5ExWcpAc4fWXz3025SA0ym8%2BNRj%2FJgGkX0CkOfPfY4aE4%2BO4ZR%2B0g0889k0XPc5bjEYtZzcIWNQfigcRiWSGSIamAC1n%2BlyIhoh%2ByqC5a3UR4NLtqWXQyGmddFX5GIZHqbgh1uylGo%2FzDrvDX5zbeSnYwp2OmW02wjiWxW%2B8JaVRGC9fxIyh1nXrF%2FOg4ZY0dMXcyWngBoBwj7FBIn6fc6R5IqMEVLXeq3xKEjGEejc57mLnwUxamk73FnnVVOkrMdrr0k6Ra5K7tF5h5gt9DjJeG1aIk4p1Iw4T65%2FbL%2Bj2sPMlH1xaoba6QJfkOfIrZt5%2B3XihUYIIHuhn3VpT1HPItJp0Kfus2PYgnbWBcNr91fvswgzxPtGpmweB2DgG4nG1VgYVR5HpFe8DR6O7HQ%2BzCR3M1IPpO4B8TjAC2VmfEKrdUwE2hnih4k3HOOhxWFu%2Bt8%2FocRn%2F49RNPW3vv1%2FkSp2sPo8Q%2BvqkznAmRqwXlhxXygKz7vsNmTOVPov4IPMuMbvKMv4uImQ2ey8JiHKIj09Yreml6JWLg9xyOuANmwJuUE14ywwLH1XiZXs0SMzGmIMNM9t1oefZjcNCbf0Q6pDGeWrklFly2uaqP%2B67cLU%2Bxdv9fxEUdWxrt%2FhIXe3W65fq36v6BKsgeDkFYn3tscXnb1g3KwgVlJDJxNA563Zsd0eJbH8YdHDm7Y%3D&__ASYNCPOST=true&ctl00%24plcMain%24lt%24plcMainContentArea%24leftZm%24TollCalc_1%24btnCal=Calculate%20Toll"
            response = await make_async_post_request(session,url,response_type='text',max_retries=10,headers=headers,payload=payload,msg=value)

            if response is not None:
                soup = BeautifulSoup(response, "lxml")

                cash_total_div = soup.find(
                    "div",
                    {
                        "id": "ctl00_plcMain_lt_plcMainContentArea_leftZm_TollCalc_1_CashTotal"
                    },
                )
                cash_total = cash_total_div.find(
                    "span", class_="tollDollar"
                ).text.strip()
                ezpass_total = cash_total_div.find_all("span", class_="tollDollar")[
                    1
                ].text.strip()
                trip_30_39 = cash_total_div.find_all("span", class_="tollDollar")[
                    2
                ].text.strip()
                trip_40_plus = cash_total_div.find_all("span", class_="tollDollar")[
                    3
                ].text.strip()

                final.loc[i, "CashTotal"] = cash_total
                final.loc[i, "EZPassTotal"] = ezpass_total
                final.loc[i, "Trip30to39"] = trip_30_39
                final.loc[i, "Trip40Plus"] = trip_40_plus

        else:
            final.loc[i, "CashTotal"] = np.nan
            final.loc[i, "EZPassTotal"] = np.nan
            final.loc[i, "Trip30to39"] = np.nan
            final.loc[i, "Trip40Plus"] = np.nan

        pbar.update(1)
        await asyncio.sleep(3)

    async def track_progress():
        async with aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(ssl=False),
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=200),
        ) as session:
            tasks = []

            with tqdm(total=len(final), desc="Processing") as pbar:
                for i in range(len(final)):
                    task = process_combination(session, i, pbar)
                    tasks.append(task)

                await asyncio.gather(*tasks)

    asyncio.run(track_progress())

    final.sort_values(
        by=["vehicle_classes", "from_loc_ids", "to_loc_ids"], inplace=True
    )

    filename = f"bronze_data_maine.csv"
    fp = storage.get_csv_storage_path(filename)
    storage.write_csv(final, filename)

    return fp


def transform_to_silver_data(bronze_data):
    storage = get_storage(Path(__file__))
    filename = f"silver_data_maine.csv"
    fp = storage.get_csv_storage_path(filename)

    df  =  transform_data(input_file= bronze_data,
                payment_type= ['CashTotal','EZPassTotal','Trip30to39','Trip40Plus'],
                vehicle_type= 'vehicle_classes',
                entry_col= 'entry name',
                exit_col= 'exit name',
                system_type= 'tickestsystem')
    
    # df['rates'] = df['rates'].astype(str).str.replace('$0.00', '-1')
    df['rates'] = df['rates'].astype(str).str.replace('$', '')
    df['rates'] = df['rates'].astype(float)

    df['rates'] = df['rates'].replace([0,0.00],-1)

    storage.write_csv(df, filename)
    return fp


def transform_to_gold_data(silver_data):
    storage = get_storage(Path(__file__))
    filename = f"gold_data_maine.csv"
    fp = storage.get_csv_storage_path(filename)

    df = transform_to_o_d_matrix(
        data_file=silver_data,
        entry_col="entry_name",
        exit_col="exit_name",
        vehicle_class_col="vehicle_type",
        pay_col="payment_type",
        rate_col="rates",
        system_type="ticketsystem",
    )

    storage.write_csv(df, filename)


def transform(bronze_data):
    try:
        print("Tranforming bronze data to gold data...")
        silver_data = transform_to_silver_data(bronze_data)
        transform_to_gold_data(silver_data)
        print("O/D matrix created successfully..")
    except Exception as e:
        print(f"An error occurred in the transform function: {e}")




