
common_functions.cpp
 
 
#include<custom_headers.h>
 
 
 
//function declaration:
 
//workflow assign
void start_workflow(char*** matrix,int rows,int cols, char* wf_name)
{
 
int* attachment_types=new int[rows];
   tag_t* attachments=new tag_t[rows];
tag_t item=NULLTAG;
tag_t item_rev=NULLTAG;
tag_t process=NULLTAG;
tag_t process_template=NULLTAG;
char* process_template_name=NULL;
 
for(int i=0;i<rows;i++)
{
ITEM_find_item(matrix[i][0],&item);
ITEM_ask_latest_rev(item,&item_rev);
attachment_types[i]=EPM_target_attachment;
attachments[i]=item_rev;
}
 
ITKCALL(EPM_find_process_template(wf_name,&process_template));
ITKCALL(AOM_ask_value_string(process_template,"object_name",&process_template_name));
cout<<"process template : "<< process_template_name<<endl;
 
ITKCALL(EPM_create_process(
   "My Workflow Instance",
   "",
   process_template,
   rows,
   attachments,
   attachment_types,
   &process
));
//ITKCALL(EPM_add_attachments(process,rows,attachments,attachment_types));
 
 
}
 
 
//function for BOM creation
 
void bom_line_creation(char* csv_file)
{
// declaration:
tag_t window= NULLTAG;
tag_t parent=NULLTAG;
tag_t child=NULLTAG;
tag_t item=NULLTAG;
tag_t item_revision=NULLTAG;
tag_t bv_tag=NULLTAG;
tag_t bvr_tag=NULLTAG;
char*** matrix=NULL;
int rows=0,cols=0;
// logic build
 
read_csv_file(csv_file,&matrix,&rows,&cols);
 
cout<<"************************Started creating BOM************************************************"<<endl;
 
ITKCALL(BOM_create_window(&window));
 
for(int i=0;i<rows;i++)
{
ITKCALL(ITEM_find_item(matrix[i][0],&item));
ITKCALL(ITEM_ask_latest_rev(item,&item_revision));
 
 
 
if(i==0)
{
AOM_refresh(item_revision, TRUE);
ITKCALL(PS_create_bv_with_bvr(matrix[i][1],"",NULLTAG,"A","",TRUE,item_revision,&bv_tag,&bvr_tag));
ITKCALL(AOM_save_without_extensions(bv_tag));
ITKCALL(AOM_save_without_extensions(bvr_tag));
ITKCALL(BOM_set_window_top_line(window, item, item_revision,NULLTAG,&parent));
cout<<"parent -> "<<matrix[i][0]<<": added successfully....."<<endl;
}
else
{
ITKCALL(BOM_line_add(parent,item,item_revision,NULLTAG,&child));
cout<<"child -> "<<matrix[i][0]<<": added successfully....."<<endl;
}
 
}
 
 
 
ITKCALL(BOM_save_window(window));
ITKCALL(BOM_close_window(window));
 
cout<<"************************BOM created successfully************************************************"<<endl;
 
 
 
 
}
 
 
//function for folder fetching and if not found creation
 
tag_t find_create_folder(char* name, char* user_id)
{
 
 
//Declartion part
int ifail=ITK_ok;
char* fail_msg=NULL;
int count=0,h=0;
tag_t* results=NULL;
tag_t query = NULLTAG;
tag_t folder_tag=NULL;
tag_t home=NULLTAG;
tag_t user_tag=NULLTAG;
 
//query fetching for General...
 
cout<<"*********************stared fetching the folder *****************************"<<endl;
ifail=QRY_find2("General...", &query);
 
if(ifail !=ITK_ok)
{
EMH_ask_error_text(ifail,&fail_msg);
cout<< "Query fetching failed : "<<fail_msg;
return NULLTAG;
}
 
 
//executing querty to fetch the custom folder
 
char *entries[2] = {"Name","Type"}; //Type -> Folder, Name-> custom_items
char *values[2] = {name,"Folder"};
 
ifail=QRY_execute(
   query,
   2,
   entries,
   values,
   &count,
   &results
);
 
if(results ==NULL)
{
 
//user retrieve
cout<<"folder not found creating the folder under the user home folder"<<endl;
cout<<"*********************started creating the folder*****************************"<<endl;
ifail=SA_find_user2(user_id,&user_tag);
if(ifail !=ITK_ok)
{
EMH_ask_error_text(ifail,&fail_msg);
cout<< "USER retrieval failed : "<<fail_msg;
return NULLTAG;
}
 
// AOM_ask_value_string(home_tag,"object_string",&home_name);
// AOM_ask_value_string(user_tag,"object_string",&home_name);
//ifail=AOM_ask_value_tags(user_tag,"my_home_folder",&h,&home_tag);
//ifail=AOM_ask_value_tags(user,"my_home_folder",&n,&home);
ifail=SA_ask_user_home_folder(user_tag,&home);
 
if(ifail !=ITK_ok)
{
EMH_ask_error_text(ifail,&fail_msg);
cout<< "Home folder retrieval failed : "<<fail_msg<<endl;
return NULLTAG;
}
 
 
 
ifail=FL_create2(name,"",&folder_tag);
ifail=FL_insert(home,folder_tag,999);       
ifail=AOM_save_with_extensions(folder_tag);
ifail=AOM_save_with_extensions(home);
 
if(folder_tag==NULLTAG)
{
cout<<"folder creation failed";
return folder_tag;
}
}
 
else
{
folder_tag=results[0];
}
 
 
cout<<"Folder Name:"<<name<<"\nFolder fetched or created successfully!!!"<<endl;
cout<<"******************************completed**********************************************"<<endl<<endl;
 
return folder_tag;
}
 
 
//fucntion for printing the data in the matrix
void print_matrix(char*** matrix, int rows, int cols)
{
 
cout<<"********************printing the csv data******************************"<<endl<<endl;
for(int i=0;i<rows;i++)
{
for(int j=0;j<cols;j++)
{
cout<<matrix[i][j]<<"        ";
}
cout<<endl;
}
cout<<"*****************************end*****************************************"<<endl<<endl;
}
 
 
//fucntion for reading the csv file
void read_csv_file(char* file_path, char**** attributes, int* rows, int* cols)
{
 
//declaration:
 
char* token=NULL;
char* csv_file =file_path;
char line[512];
int index=0;
int row=0;
char*** attribute_values= new char**[100];
FILE *fp;
fp = fopen(csv_file, "r");
 
//file existence checking
if (!fp)
{
printf("File not found\n");
return ;
}
 
//reading the file
cout<<"*****************************reading the csv file*********************************"<<endl;
while (fgets(line, sizeof(line), fp))
{
// remove newline
 
index=0;
//row creationg
 
attribute_values[row] = new char*[100];
 
line[strcspn(line, "\n")] = 0;
 
printf("Record found: %s\n", line);
 
 
token = strtok(line, ",");
 
while (token != NULL)
{
//col creation
attribute_values[row][index] = new char[strlen(token) + 1];
 
//attribute_values[row][index] =(char*)malloc(strlen(token) + 1);
strcpy(attribute_values[row][index++], token);
token = strtok(NULL, ",");
 
}
 
//row increment
 
row+=1;
 

 
}
 cout<<"*****************************Completed*********************************"<<endl<<endl;
*attributes=attribute_values;
*rows=row;
*cols=index;
}
 
 
