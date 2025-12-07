import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

items_2 = pd.read_csv("C:\\Users\\USER\\Desktop\\supply-chain-project\\Workshop_2\\Items(2).tsv", sep='\t')
orders_2 = pd.read_csv("C:\\Users\\USER\\Desktop\\supply-chain-project\\Workshop_2\\Orders(2).tsv", sep='\t')
print(orders_2.head())
skus_2 = pd.read_csv("C:\\Users\\USER\\Desktop\\supply-chain-project\\Workshop_2\\SKU(2).tsv", sep='\t')
print(skus_2.head())
stockOut_2 = pd.read_csv("C:\\Users\\USER\\Desktop\\supply-chain-project\\Workshop_2\\StockOuts(2).tsv", sep='\t')
suppliers_2 = pd.read_csv("C:\\Users\\USER\\Desktop\\supply-chain-project\\Workshop_2\\Suppliers(2).tsv", sep='\t')

orders_2['date'] = pd.to_datetime(orders_2['date'])

print(orders_2.dtypes)
def display_sales_ref_per_month(ref):
    orders_of_ref = orders_2[orders_2['Ref'] == ref]
    orders_of_ref_per_month = [0] * 12

    for _, item in orders_of_ref.iterrows():
        month_index = item["date"].month - 1
        orders_of_ref_per_month[month_index] += item["DeliveryQty"]

    plt.plot(
        range(1, 13), 
        orders_of_ref_per_month, 
        marker='o', 
        linestyle='-', 
        linewidth=2, 
        color='royalblue'
    )
    plt.title(f'Monthly Sales for Item Reference: {ref}')
    plt.xlabel('Month')
    plt.ylabel('Quantity Sold')
    plt.xticks(range(1, 13))
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.tight_layout()
    plt.show()


#display_sales_ref_per_month(10014552) 
import pandas as pd
import matplotlib.pyplot as plt

def display_sales_ref_per_week(ref):
    orders_of_ref = orders_2[orders_2['Ref'] == ref].copy()
    # Extraire la semaine ISO
    orders_of_ref['week'] = orders_of_ref['date'].dt.isocalendar().week
    
    # Grouper par semaine et sommer les quantités
    weekly_sales = (
        orders_of_ref
        .groupby('week', as_index=False)['DeliveryQty']
        .sum()
        .sort_values('week')
    )
    plt.figure(figsize=(9, 5))
    plt.plot(
        weekly_sales['week'],
        weekly_sales['DeliveryQty'],
        marker='o',
        color='seagreen',
        linewidth=2
    )
    plt.title(f'Quantité livrée par semaine – Référence {ref}')
    plt.xlabel('Semaine')
    plt.ylabel('Quantité livrée')
    plt.xticks(range(1, 53))
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.tight_layout()
    plt.show()

    
display_sales_ref_per_week(10014552)



def display_net_amount_per_week():
  
    orders_2['date'] = pd.to_datetime(orders_2['date'])
    
    #  Extraire le numéro de semaine
    orders_2['week'] = orders_2['date'].dt.isocalendar().week

    weekly_net_amount = (
        orders_2
        .groupby('week', as_index=False)['LokadNetAmount']
        .sum()
        .sort_values('week')
    )

    plt.figure(figsize=(9, 5))
    plt.plot(
        weekly_net_amount['week'],
        weekly_net_amount['LokadNetAmount'],
        marker='o',
        color='teal',
        linewidth=2
    )
    plt.title('Net Amount per Week')
    plt.xlabel('Week')
    plt.ylabel('Total LokadNetAmount')
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.tight_layout()
    plt.show()

display_net_amount_per_week()
