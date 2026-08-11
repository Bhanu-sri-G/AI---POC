//custom header files
#include<custom_headers.h>
 
 
// main function to execute the code
 
int ITK_user_main(int argc, char* argv[]){
 
// error handler
int ifail=ITK_ok;
TC_printf("\n\t ------ Attempting login to Teamcenter -----\t\n\n");
 
//login details
char* user_name= ITK_ask_cli_argument("-u=");
char* password= ITK_ask_cli_argument("-p=");
char* group= ITK_ask_cli_argument("-g=");
char* csv_file=ITK_ask_cli_argument("-csv_file=");
ITKCALL(ITK_init_module(user_name,password,group));
 
//declartion:
 
char*** matrix=NULL;
int rows=0, cols=0;
 
TC_printf("\n\t ------ Login Successful -----\t\n\n");       
 
read_csv_file(csv_file,&matrix,&rows,&cols);
 
//find_create_folder("praveen",user_name);
 
//print_matrix(matrix,rows,cols);
 
//bom_line_creation(csv_file);,
ITKCALL(ITK_exit_module(TRUE));
ITKCALL(ITK_init_module("Name","9989","dba"));
start_workflow(matrix,rows,cols,"test_workflow");
ITKCALL(ITK_exit_module(TRUE));
 
 
 
return ifail;
}
