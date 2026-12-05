#%% library
!uv add openpyxl
import pandas as pd

#%% Loading the dataset
df_ER1 = pd.read_csv("../data/HospitalER-Part1.csv",sep=";")
df_ER1

# %% Loading the 2nd dataset
df_ER2 = pd.read_csv("../data/HospitalER-Part2.csv",sep=";")
df_ER2

# %% Loading the mapping dataset
df_mapping = pd.read_excel("../data/Mapping_Table_Hospital.xlsx")
df_mapping

# %% Combining the two ER datasets
df_ER = pd.concat([df_ER1, df_ER2])
df_ER  # verification of concatenation

#%% Checking concatenation
df_ER1.shape
df_ER2.shape
df_ER.shape

#%% Checking columns of datasets
df_ER.columns
df_mapping.columns


#%% Merging the data with the mapping table
df_merged = pd.merge(df_ER, df_mapping, how='left', left_on='patient_gender', right_on='patient_gender')
df_merged

#Technical Questions
#%%Columns and lines in original dataset
df_ER1.shape
df_ER2.shape
df_ER.shape

#%% Columns and lines in merged dataset
df_merged.shape

#%% Column names in merged dataset
df_merged.columns

#%% Top 5 lines in merged dataset
df_merged.head(5)

#%% Last 5 lines in merged dataset
df_merged.tail(5)

#%% General statistics of merged dataset
df_merged.describe(include='all')


#Business Questions
#%% Number of visits at hospital
df_merged['patient_id'].nunique()

#%% Visits per gender
df_merged['patient_gender'].value_counts()

#%% Top 3 departments with most visits
df_merged['department_referral'].value_counts().head(3)

#%% Average satisfaction of patients
df_merged['patient_sat_score_on_20'].mean().round(2)

#%% Average waiting time of patients
df_merged['patient_waittime'].mean().round(2)

#%% Exporting tables of technical analysis to an Excel file
dict_technical_analysis={
    "What is the number of lines and columns in our original datasets and in our final dataset ?": {
        "Sales_MedicStore_part1.csv": df_sales1.shape,
        "Sales_MedicStore_part2.csv": df_sales2.shape,
        "Mapping.xlsx": df_mapping.shape,
        "Final Dataset": df_final.shape},
    "What are the column names in the final dataset ?": df_final.columns,
    "What are the top 5 lines of the final dataset ?": df_final.head(5),
    "What are the last 5 lines of the final dataset ?": df_final.tail(5),
    "What are the general statistics of the final dataset ?": df_final
}
df_technical_analysis= pd.DataFrame(list(dict_technical_analysis.items()), columns=['Question', 'Answer'])
df_technical_analysis.to_excel("../data/Technical_Analysis_Results.xlsx", index=False)
df_technical_analysis

#%%
dict_business_analysis={
    "What is the number of orders ?": df_final["Order ID"].nunique(),
    "What is the total sales amount ?": total_sales,
    "What are the top 3 customers by number of purchases by quantity ?": df_final["Customer Name"].value_counts().head(3).to_dict(),
    "What is the total Sales for France ?": Sales_France,
    "How much does the total Sales for France represent compare to the total global Sales ?": Sales_France_percentage
}
df_business_analysis= pd.DataFrame(list(dict_business_analysis.items()), columns=['Question', 'Answer'])
df_business_analysis.to_excel("../data/Business_Analysis_Results.xlsx", index=False)
df_business_analysis
