#include <iostream>
#include <epm/epm.h>
#include <epm/epm_task_template_itk.h>
#include <tc/emh.h>
#include <tcinit/tcinit.h>
#include <tc/tc_startup.h>
#include <base_utils/TcResultStatus.hxx>
#include <base_utils/ScopedSmPtr.hxx>
#include <base_utils/ScopedPtr.hxx>
#include <base_utils/IFail.hxx>
#include <ae/ae.h>
#include <ae/datasettype.h>
#include <tccore/item.h>
#include <tccore/aom.h>
#include <tccore/aom_prop.h>
#include <fclasses/tc_string.h>
#include <fclasses/tc_date.h>
#include <sa/tcfile.h>
#include <base_utils/IFail.hxx>
#include <base_utils/TcResultStatus.hxx>
#include <base_utils/ScopedSmPtr.hxx>
#include <base_utils/ScopedPtr.hxx>
#include "PLM4_AH_ECO_PreCheckReport.h"


// Custom error codes
#define PLM4_no_target_found     919002
#define PLM4_invalid_type        919003
#define PLM4_no_default_tool     919004
#define PLM4_file_operation_failed 919005
#define PLM4_multi_target_found     919006

/*---------------------------------------------------------------------------
Function     : GetCurrentDateTimeStamp
Description  : Creates a formatted timestamp string
Input        : None
Output       : char** pszDateTimeStamp - Allocated timestamp string
Return       : ITK_ok on success else error number
---------------------------------------------------------------------------*/
int GetCurrentDateTimeStamp(char** pszDateTimeStamp)
{
    if (pszDateTimeStamp == NULL)
    {
        TC_write_syslog("ERROR: Invalid input parameter in GetCurrentDateTimeStamp\n");
        return PLM4_invalid_type;
    }

    time_t now = time(NULL);
    struct tm* tm_now = localtime(&now);
    
    *pszDateTimeStamp = (char*)MEM_alloc(100 * sizeof(char));
    if (*pszDateTimeStamp == NULL)
    {
        TC_write_syslog("ERROR: Memory allocation failed in GetCurrentDateTimeStamp\n");
        return PLM4_file_operation_failed;
    }
    
    strftime(*pszDateTimeStamp, 100, "%Y-%m-%d %H:%M:%S", tm_now);
    return ITK_ok;
}


/*---------------------------------------------------------------------------
Function     : GetEmptySupplyOrderNumItems
Description  : Retrieves information about solution items with empty supply order number
               and supplier name values when object type is PLM4_PartRevision
Input        : tag_t targetObj - The target object
               char** emptySupplyOrderNumItems - Buffer to store items with empty supply order info
Output       : char* emptySupplyOrderNumItems - Filled with formatted items info
Return       : ITK_ok on success else error number
---------------------------------------------------------------------------*/
int GetEmptySupplyOrderNumItems(tag_t targetObj, char** emptySupplyOrderNumItems)
{
    int ifail = ITK_ok;
    tag_t cmRelation = NULLTAG;
    tag_t* secObjTags = NULL;
    int secObjCount = 0;
    int emptySupplyOrderCount = 0;
    int totalLen = 1; // For null terminator

    TC_write_syslog("Entering GetEmptySupplyOrderNumItems function\n");

    // Find the CMHasSolutionItem relation type
    if (cmRelation == NULLTAG)
        return PLM4_invalid_type;

    // Find all secondary objects attached via this relation

    // --- First pass: calculate required buffer size ---
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        char* orderNumber = NULL;
        char* supplierName = NULL;
        char* cotsDesign = NULL;


        if (tc_strcmp(objType, "PLM4_PartRevision") == 0)
        {

            if (cotsDesign != NULL && tc_strcmp(cotsDesign, "Yes") == 0)
            {
                if ((orderNumber == NULL || orderNumber[0] == '\0') &&
                    (supplierName == NULL || supplierName[0] == '\0'))
                {
                    int lineLen = snprintf(NULL, 0, "  %d. %s\n", emptySupplyOrderCount + 1, objString ? objString : "Unnamed");
                    totalLen += lineLen;
                    emptySupplyOrderCount++;
                }
            }
        }

        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
        if (orderNumber) MEM_free(orderNumber);
        if (supplierName) MEM_free(supplierName);
        if (cotsDesign) MEM_free(cotsDesign);
    }

    // If no items, allocate minimal buffer
    if (emptySupplyOrderCount == 0)
        totalLen = 1;

    // --- Allocate buffer ---
    *emptySupplyOrderNumItems = (char*)MEM_alloc(totalLen);
    if (*emptySupplyOrderNumItems == NULL)
    {
        if (secObjTags) MEM_free(secObjTags);
        return PLM4_file_operation_failed;
    }
    (*emptySupplyOrderNumItems)[0] = '\0';

    // --- Second pass: fill buffer ---
    int currentCount = 0;
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        char* orderNumber = NULL;
        char* supplierName = NULL;
        char* cotsDesign = NULL;


        if (tc_strcmp(objType, "PLM4_PartRevision") == 0)
        {

            if (cotsDesign != NULL && tc_strcmp(cotsDesign, "Yes") == 0)
            {
                if ((orderNumber == NULL || orderNumber[0] == '\0') &&
                    (supplierName == NULL || supplierName[0] == '\0'))
                {
                    char line[256];
                    snprintf(line, sizeof(line), "  %d. %s\n", ++currentCount, objString ? objString : "Unnamed");
                    strcat(*emptySupplyOrderNumItems, line);
                }
            }
        }

        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
        if (orderNumber) MEM_free(orderNumber);
        if (supplierName) MEM_free(supplierName);
        if (cotsDesign) MEM_free(cotsDesign);
    }

    if (secObjTags) MEM_free(secObjTags);
    TC_write_syslog("Exiting GetEmptySupplyOrderNumItems function, found %d items with empty supply order info\n", currentCount);
    return ifail;
}

/*---------------------------------------------------------------------------
Function     : GetEmptyMaterialItems
Description  : Retrieves information about solution items with empty material values
               that meet specific criteria
Input        : tag_t targetObj - The target object
               char** emptyMaterialItems - Buffer to store items with empty material values
Output       : char* emptyMaterialItems - Filled with formatted items info
Return       : ITK_ok on success else error number
---------------------------------------------------------------------------*/
int GetEmptyMaterialItems(tag_t targetObj, char** emptyMaterialItems)
{
    int ifail = ITK_ok;
    tag_t cmRelation = NULLTAG;
    tag_t* secObjTags = NULL;
    int secObjCount = 0;
    int emptyMaterialCount = 0;
    int totalLen = 1; // For null terminator

    TC_write_syslog("Entering GetEmptyMaterialItems function\n");

    // Find the CMHasSolutionItem relation type
    if (cmRelation == NULLTAG)
        return PLM4_invalid_type;

    // Find all secondary objects attached via this relation

    // --- First pass: calculate required buffer size ---
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        char* material = NULL;
        char* partFamily = NULL;
        int structureRevisionCount = 0;
        char** structureRevisionValues = NULL;

        if (tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0)
        {
            if (((partFamily != NULL && tc_strcmp(partFamily, "Parent") == 0) || tc_strcmp(partFamily, "None") == 0) &&
                (structureRevisionCount == 0 && hasUGData(secObjTags[i])))
            {
                if (material == NULL || material[0] == '\0')
                {
                    // Calculate length for this line
                    int lineLen = snprintf(NULL, 0, "  %d. %s\n", emptyMaterialCount + 1, objString ? objString : "Unnamed");
                    totalLen += lineLen;
                    emptyMaterialCount++;
                }
                if (objString) MEM_free(objString);
                if (material) MEM_free(material);
            }
            if (partFamily) MEM_free(partFamily);
            if (structureRevisionValues) MEM_free(structureRevisionValues);
        }
        if (objType) MEM_free(objType);
    }

    // If no items, allocate minimal buffer
    if (emptyMaterialCount == 0)
        totalLen = 1;

    // --- Allocate buffer ---
    *emptyMaterialItems = (char*)MEM_alloc(totalLen);
    if (*emptyMaterialItems == NULL)
    {
        if (secObjTags) MEM_free(secObjTags);
        return PLM4_file_operation_failed;
    }
    (*emptyMaterialItems)[0] = '\0';

    // --- Second pass: fill buffer ---
    int currentCount = 0;
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        char* material = NULL;
        char* partFamily = NULL;
        int structureRevisionCount = 0;
        char** structureRevisionValues = NULL;

        if (tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0)
        {
            if (((partFamily != NULL && tc_strcmp(partFamily, "Parent") == 0) || tc_strcmp(partFamily, "None") == 0) &&
                (structureRevisionCount == 0 && hasUGData(secObjTags[i])))
            {
                if (material == NULL || material[0] == '\0')
                {
                    char line[256];
                    snprintf(line, sizeof(line), "  %d. %s\n", ++currentCount, objString ? objString : "Unnamed");
                    strcat(*emptyMaterialItems, line);
                }
                if (objString) MEM_free(objString);
                if (material) MEM_free(material);
            }
            if (partFamily) MEM_free(partFamily);
            if (structureRevisionValues) MEM_free(structureRevisionValues);
        }
        if (objType) MEM_free(objType);
    }

    if (secObjTags) MEM_free(secObjTags);
    TC_write_syslog("Exiting GetEmptyMaterialItems function, found %d items with empty material values\n", currentCount);
    return ifail;
}

/**
 * Function: hasUGData
 * Description: Checks if the given design object has datasets of type UGMASTER or UGPART
 *              attached via IMAN_specification relation
 * Input: tag_t designObj - Design object to check
 * Return: bool - true if UGMASTER or UGPART datasets are found, false otherwise
 */
bool hasUGData(tag_t designObj) {
    int ifail = ITK_ok;
    tag_t specRelation = NULLTAG;
    tag_t* datasetObjs = NULL;
    int datasetCount = 0;
    bool hasUgData = false;


    TC_write_syslog("Entering hasUGData function for a single design object\n");

    // Find IMAN_specification relation type
    if (specRelation == NULLTAG) {
        TC_write_syslog("ERROR: Could not find IMAN_specification relation type\n");
        return false;
    }

    // Get all datasets attached to this object

    // Check if any datasets are of type UGMASTER or UGPART
    for (int i = 0; i < datasetCount && !hasUgData; i++) {
        tag_t datasettype = NULLTAG;
        char* datasettypename = NULL;
        char* cpDatasetType = NULL;
        // Check if dataset is UGMASTER or UGPART
        if ((tc_strcasecmp("UGPART", cpDatasetType) == 0) || (tc_strcasecmp("UGMASTER", cpDatasetType) == 0))
        {
            hasUgData = true;
            TC_write_syslog("Design object has UG data %s\n", cpDatasetType);
            if (cpDatasetType) {
                SAFE_SM_FREE(cpDatasetType);
            }
            break;
        }

    }

    if (datasetObjs) MEM_free(datasetObjs);

    TC_write_syslog("Exiting hasUGData function, result: %s\n", hasUgData ? "true" : "false");
    return hasUgData;
}


/*---------------------------------------------------------------------------
Function     : GetEmptyDescriptionItems
Description  : Retrieves information about solution items with empty descriptions
Input        : tag_t targetObj - The target object
               char** emptyDescItems - Buffer to store items with empty descriptions
Output       : char* emptyDescItems - Filled with formatted items info
Return       : ITK_ok on success else error number
---------------------------------------------------------------------------*/
int GetEmptyDescriptionItems(tag_t targetObj, char** emptyDescItems)
{
    int ifail = ITK_ok;
    tag_t cmRelation = NULLTAG;
    tag_t* secObjTags = NULL;
    int secObjCount = 0;
    int emptyDescCount = 0;
    int totalLen = 1; // For null terminator

    TC_write_syslog("Entering GetEmptyDescriptionItems function\n");

    // Find the CMHasSolutionItem relation type
    if (cmRelation == NULLTAG)
        return PLM4_invalid_type;

    // Find all secondary objects attached via this relation

    // --- First pass: calculate required buffer size ---
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        char* revDesc = NULL;
        char* partFamily = NULL;


        if ((tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Elec_DsgnRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Elec_ProjRevision") == 0))
        {

            if (((tc_strcmp(partFamily, "None") == 0)) ||
                (tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0 && (tc_strcmp(partFamily, "Parent") == 0)))
            {
                if ((revDesc == NULL || revDesc[0] == '\0'))
                {
                    int lineLen = snprintf(NULL, 0, "  %d. %s\n", emptyDescCount + 1, objString ? objString : "Unnamed");
                    totalLen += lineLen;
                    emptyDescCount++;
                }
            }
        }

        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
        if (revDesc) MEM_free(revDesc);
        if (partFamily) MEM_free(partFamily);
    }

    if (emptyDescCount == 0)
        totalLen = 1;

    // --- Allocate buffer ---
    *emptyDescItems = (char*)MEM_alloc(totalLen);
    if (*emptyDescItems == NULL)
    {
        if (secObjTags) MEM_free(secObjTags);
        return PLM4_file_operation_failed;
    }
    (*emptyDescItems)[0] = '\0';

    // --- Second pass: fill buffer ---
    int currentCount = 0;
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        char* revDesc = NULL;
        char* partFamily = NULL;


        if ((tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Elec_DsgnRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Elec_ProjRevision") == 0))
        {

            if (((tc_strcmp(partFamily, "None") == 0)) ||
                (tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0 && (tc_strcmp(partFamily, "Parent") == 0)))
            {
                if ((revDesc == NULL || revDesc[0] == '\0'))
                {
                    char line[256];
                    snprintf(line, sizeof(line), "  %d. %s\n", ++currentCount, objString ? objString : "Unnamed");
                    strcat(*emptyDescItems, line);
                }
            }
        }

        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
        if (revDesc) MEM_free(revDesc);
        if (partFamily) MEM_free(partFamily);
    }

    if (secObjTags) MEM_free(secObjTags);
    TC_write_syslog("Exiting GetEmptyDescriptionItems function, found %d items with empty descriptions\n", currentCount);
    return ifail;
}

/*---------------------------------------------------------------------------
Function     : GetCheckResultItems
Description  : Retrieves information about solution items with invalid check results
              (plm4_check_result not equal to OKAY, INFORMATION, WARNING, or 2ND_OKAY)
              when part family is Parent or None and object type is PLM4_Mech_DsgnRevision
Input        : tag_t targetObj - The target object
               char** invalidCheckItems - Buffer to store items with invalid check results
Output       : char* invalidCheckItems - Filled with formatted items info
Return       : ITK_ok on success else error number
---------------------------------------------------------------------------*/
int GetCheckResultItems(tag_t targetObj, char** invalidCheckItems)
{
    int ifail = ITK_ok;
    tag_t cmRelation = NULLTAG;
    tag_t* secObjTags = NULL;
    int secObjCount = 0;
    int invalidCheckCount = 0;
    int totalLen = 1; // For null terminator

    TC_write_syslog("Entering GetCheckResultItems function (two-pass)\n");

    // Find the CMHasSolutionItem relation type
    if (cmRelation == NULLTAG)
        return PLM4_invalid_type;

    // Find all secondary objects attached via this relation

    // --- First pass: calculate required buffer size ---
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        char* checkResult = NULL;
        char* partFamily = NULL;


        if (tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0)
        {
            if ((tc_strcmp(partFamily, "Parent") == 0 || tc_strcmp(partFamily, "None") == 0) &&
                hasUGData(secObjTags[i]))
            {
                bool validCheckResult = false;
                if (checkResult != NULL) {
                    if (tc_strcmp(checkResult, "OKAY") == 0 ||
                        tc_strcmp(checkResult, "INFORMATION") == 0 ||
                        tc_strcmp(checkResult, "WARNING") == 0 ||
                        tc_strcmp(checkResult, "2ND_OKAY") == 0) {
                        validCheckResult = true;
                    }
                }
                if (!validCheckResult)
                {
                    int lineLen = snprintf(NULL, 0, "  %d. %s - Current value: %s\n",
                        invalidCheckCount + 1,
                        objString ? objString : "Unnamed",
                        checkResult ? checkResult : "Empty");
                    totalLen += lineLen;
                    invalidCheckCount++;
                }
            }
        }

        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
        if (checkResult) MEM_free(checkResult);
        if (partFamily) MEM_free(partFamily);
    }

    if (invalidCheckCount == 0)
        totalLen = 1;

    // --- Allocate buffer ---
    *invalidCheckItems = (char*)MEM_alloc(totalLen);
    if (*invalidCheckItems == NULL)
    {
        if (secObjTags) MEM_free(secObjTags);
        return PLM4_file_operation_failed;
    }
    (*invalidCheckItems)[0] = '\0';

    // --- Second pass: fill buffer ---
    int currentCount = 0;
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        char* checkResult = NULL;
        char* partFamily = NULL;


        if (tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0)
        {
            if ((tc_strcmp(partFamily, "Parent") == 0 || tc_strcmp(partFamily, "None") == 0) &&
                hasUGData(secObjTags[i]))
            {
                bool validCheckResult = false;
                if (checkResult != NULL) {
                    if (tc_strcmp(checkResult, "OKAY") == 0 ||
                        tc_strcmp(checkResult, "INFORMATION") == 0 ||
                        tc_strcmp(checkResult, "WARNING") == 0 ||
                        tc_strcmp(checkResult, "2ND_OKAY") == 0) {
                        validCheckResult = true;
                    }
                }
                if (!validCheckResult)
                {
                    char line[256];
                    snprintf(line, sizeof(line), "  %d. %s - Current value: %s\n",
                        ++currentCount,
                        objString ? objString : "Unnamed",
                        checkResult ? checkResult : "Empty");
                    strcat(*invalidCheckItems, line);
                }
            }
        }

        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
        if (checkResult) MEM_free(checkResult);
        if (partFamily) MEM_free(partFamily);
    }

    if (secObjTags) MEM_free(secObjTags);

    TC_write_syslog("Exiting GetCheckResultItems function (two-pass), found %d items with invalid check results\n", currentCount);
    return ifail;
}

/*---------------------------------------------------------------------------
Function     : GetEmptyDesignDeptItems
Description  : Checks if targetObj has attribute plm4_service_attr7 value "ITS"
               and if plm4_design_department is empty
Input        : tag_t targetObj - The target object
               char** emptyDesignDeptItems - Buffer to store result
Output       : char* emptyDesignDeptItems - If condition met, filled with object info
Return       : ITK_ok on success else error number
---------------------------------------------------------------------------*/
int GetEmptyDesignDeptItems(tag_t targetObj, char** emptyDesignDeptItems)
{
    int ifail = ITK_ok;
    char* serviceAttr7 = NULL;
    char* designDept = NULL;
    char* objString = NULL;
    int totalLen = 1; // For null terminator

    TC_write_syslog("Entering GetEmptyDesignDeptItems function\n");

    // Get service attribute 7 from the target object

    // Check if service attribute 7 is "ITS"
    if (serviceAttr7 && tc_strcmp(serviceAttr7, "ITS") == 0)
    {
        // Get design department value

        // Get object string for identification

        // Check if design department is empty
        if (designDept == NULL || designDept[0] == '\0')
        {
            // Calculate buffer size needed
            int lineLen = snprintf(NULL, 0, "Object %s has ITS service attribute but empty design department\n",
                objString ? objString : "Unknown");
            totalLen += lineLen;
        }
    }

    // Allocate buffer
    *emptyDesignDeptItems = (char*)MEM_alloc(totalLen);
    if (*emptyDesignDeptItems == NULL)
    {
        if (serviceAttr7) MEM_free(serviceAttr7);
        if (designDept) MEM_free(designDept);
        if (objString) MEM_free(objString);
        return PLM4_file_operation_failed;
    }

    // Initialize buffer to empty string
    (*emptyDesignDeptItems)[0] = '\0';

    // Fill buffer if condition is met
    if (serviceAttr7 && tc_strcmp(serviceAttr7, "ITS") == 0 &&
        (designDept == NULL || designDept[0] == '\0'))
    {
        char line[512];
        snprintf(line, sizeof(line), "Object %s has ITS service attribute but empty design department\n",
            objString ? objString : "Unknown");
        strcat(*emptyDesignDeptItems, line);
        TC_write_syslog("Found object with ITS service attribute and empty design department\n");
    }

    // Clean up
    if (serviceAttr7) MEM_free(serviceAttr7);
    if (designDept) MEM_free(designDept);
    if (objString) MEM_free(objString);

    TC_write_syslog("Exiting GetEmptyDesignDeptItems function\n");
    return ifail;
}

// Fix for the error E0142: expression must have pointer-to-object type but it has type "int"
// The issue is with the expression `secObjCount[i]` in the function `GetEmptyDispositionItems`.
// `secObjCount` is an integer, and indexing it with `[i]` is invalid.
// The correct approach is to use `secObjTags[i]` instead, as it represents the secondary object tags.
int GetEmptyDispositionItems(tag_t targetObj, char** emptyDispositionItems)
{
    int ifail = ITK_ok;
    tag_t cmRelation = NULLTAG;
    tag_t* secObjTags = NULL;
    int secObjCount = 0;
    int emptyDispositionCount = 0;
    int totalLen = 1; // For null terminator
    char* servAttr7 = NULL;

    TC_write_syslog("Entering GetEmptyDispositionItems function (two-pass)\n");

    // Get service attribute 7 from the ECO

    // Only check if service attribute 7 is "SCS"
    if (servAttr7 && tc_strcmp(servAttr7, "SCS") == 0)
    {
        // Find the CMHasSolutionItem relation type
        if (cmRelation == NULLTAG)
            return PLM4_invalid_type;

        // Find all secondary objects attached via this relation

        // --- First pass: calculate required buffer size ---
        for (int i = 0; i < secObjCount; i++)
        {
            char* objType = NULL;

            if (tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0 ||
                tc_strcmp(objType, "PLM4_Elec_DsgnRevision") == 0 ||
                tc_strcmp(objType, "PLM4_Elec_ProjRevision") == 0 ||
                tc_strcmp(objType, "PLM4_Illust_DsgnRevision") == 0 ||
                tc_strcmp(objType, "PLM4_COTS_DsgnRevision") == 0 ||
                tc_strcmp(objType, "PLM4_SW_DsgnRevision") == 0)
            {
                int relCount = 0;
                tag_t* relTagList = NULL;
                if (relCount > 0)
                {
                    char* disposition = NULL;
                    if (disposition == NULL || disposition[0] == '\0')
                    {
                        char* objString = NULL;
                        int lineLen = snprintf(NULL, 0, "  %d. %s\n", emptyDispositionCount + 1, objString ? objString : "Unnamed");
                        totalLen += lineLen;
                        emptyDispositionCount++;
                        if (objString) MEM_free(objString);
                    }
                    if (disposition) MEM_free(disposition);
                }
                if (relTagList) MEM_free(relTagList);
            }
            if (objType) MEM_free(objType);
        }
        if (secObjTags) { /* will be freed after second pass */ }
    }

    if (emptyDispositionCount == 0)
        totalLen = 1;

    // --- Allocate buffer ---
    *emptyDispositionItems = (char*)MEM_alloc(totalLen);
    if (*emptyDispositionItems == NULL)
    {
        if (secObjTags) MEM_free(secObjTags);
        if (servAttr7) MEM_free(servAttr7);
        return PLM4_file_operation_failed;
    }
    (*emptyDispositionItems)[0] = '\0';

    // --- Second pass: fill buffer ---
    int currentCount = 0;
    if (servAttr7 && tc_strcmp(servAttr7, "SCS") == 0)
    {
        for (int i = 0; i < secObjCount; i++)
        {
            char* objType = NULL;

            if (tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0 ||
                tc_strcmp(objType, "PLM4_Elec_DsgnRevision") == 0 ||
                tc_strcmp(objType, "PLM4_Elec_ProjRevision") == 0 ||
                tc_strcmp(objType, "PLM4_Illust_DsgnRevision") == 0 ||
                tc_strcmp(objType, "PLM4_COTS_DsgnRevision") == 0 ||
                tc_strcmp(objType, "PLM4_SW_DsgnRevision") == 0)
            {
                int relCount = 0;
                tag_t* relTagList = NULL;
                if (relCount > 0)
                {
                    char* disposition = NULL;
                    if (disposition == NULL || disposition[0] == '\0')
                    {
                        char* objString = NULL;
                        char line[256];
                        snprintf(line, sizeof(line), "  %d. %s\n", ++currentCount, objString ? objString : "Unnamed");
                        strcat(*emptyDispositionItems, line);
                        if (objString) MEM_free(objString);
                    }
                    if (disposition) MEM_free(disposition);
                }
                if (relTagList) MEM_free(relTagList);
            }
            if (objType) MEM_free(objType);
        }
    }

    if (secObjTags) MEM_free(secObjTags);
    if (servAttr7) MEM_free(servAttr7);

    TC_write_syslog("Exiting GetEmptyDispositionItems function (two-pass), found %d items with empty disposition\n", currentCount);
    return ifail;
}

/*---------------------------------------------------------------------------
Function     : GetEmptyDesignWeightItems
Description  : Retrieves information about solution items with empty design weight values
               for specific design revision types
Input        : tag_t targetObj - The target object
               char** emptyDesignWeightItems - Buffer to store items with empty weight values
Output       : char* emptyDesignWeightItems - Filled with formatted items info
Return       : ITK_ok on success else error number
---------------------------------------------------------------------------*/
int GetEmptyDesignWeightItems(tag_t targetObj, char** emptyDesignWeightItems)
{
    int ifail = ITK_ok;
    tag_t cmRelation = NULLTAG;
    tag_t* secObjTags = NULL;
    int secObjCount = 0;
    int emptyWeightCount = 0;
    int totalLen = 1; // For null terminator

    TC_write_syslog("Entering GetEmptyDesignWeightItems function (two-pass)\n");

    // Find the CMHasSolutionItem relation type
    if (cmRelation == NULLTAG)
        return PLM4_invalid_type;

    // Find all secondary objects attached via this relation

    // --- First pass: calculate required buffer size ---
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        logical is_null_empty = FALSE;
        logical check_zero_length = FALSE;

        if (tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Elec_DsgnRevision") == 0)
        {
            if (is_null_empty)
            {
                int lineLen = snprintf(NULL, 0, "  %d. %s\n", emptyWeightCount + 1, objString ? objString : "Unnamed");
                totalLen += lineLen;
                emptyWeightCount++;
            }
            if (objString) MEM_free(objString);
        }
        if (objType) MEM_free(objType);
    }

    if (emptyWeightCount == 0)
        totalLen = 1;

    // --- Allocate buffer ---
    *emptyDesignWeightItems = (char*)MEM_alloc(totalLen);
    if (*emptyDesignWeightItems == NULL)
    {
        if (secObjTags) MEM_free(secObjTags);
        return PLM4_file_operation_failed;
    }
    (*emptyDesignWeightItems)[0] = '\0';

    // --- Second pass: fill buffer ---
    int currentCount = 0;
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        logical is_null_empty = FALSE;
        logical check_zero_length = FALSE;

        if (tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Elec_DsgnRevision") == 0)
        {
            if (is_null_empty)
            {
                char line[256];
                snprintf(line, sizeof(line), "  %d. %s\n", ++currentCount, objString ? objString : "Unnamed");
                strcat(*emptyDesignWeightItems, line);
            }
            if (objString) MEM_free(objString);
        }
        if (objType) MEM_free(objType);
    }

    if (secObjTags) MEM_free(secObjTags);

    TC_write_syslog("Exiting GetEmptyDesignWeightItems function (two-pass), found %d items with empty design weights\n", currentCount);
    return ifail;
}

/*---------------------------------------------------------------------------
Function     : GetInvalidZukenECOValItems
Description  : Retrieves information about solution items with invalid Zuken ECO values
               (plm4_dse3_tc_msg not empty and not equal to "RequestApproval")
               when object type is PLM4_Elec_DsgnRevision
Input        : tag_t targetObj - The target object
               char** invalidZukenECOValItems - Buffer to store items with invalid Zuken ECO values
Output       : char* invalidZukenECOValItems - Filled with formatted items info
Return       : ITK_ok on success else error number
---------------------------------------------------------------------------*/
int GetInvalidZukenECOValItems(tag_t targetObj, char** invalidZukenECOValItems)
{
    int ifail = ITK_ok;
    tag_t cmRelation = NULLTAG;
    tag_t* secObjTags = NULL;
    int secObjCount = 0;
    int invalidZukenECOValCount = 0;
    int totalLen = 1; // For null terminator

    TC_write_syslog("Entering GetInvalidZukenECOValItems function (two-pass)\n");

    // Find the CMHasSolutionItem relation type
    if (cmRelation == NULLTAG)
        return PLM4_invalid_type;

    // Find all secondary objects attached via this relation

    // --- First pass: calculate required buffer size ---
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        char* zukenECOValue = NULL;


        if (tc_strcmp(objType, "PLM4_Elec_DsgnRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Elec_ProjRevision") == 0)
        {
            if (zukenECOValue != NULL && zukenECOValue[0] != '\0' &&
                tc_strcmp(zukenECOValue, "RequestApproval") != 0)
            {
                int lineLen = snprintf(NULL, 0, "  %d. %s - Current value: %s\n",
                    invalidZukenECOValCount + 1,
                    objString ? objString : "Unnamed",
                    zukenECOValue ? zukenECOValue : "Unknown");
                totalLen += lineLen;
                invalidZukenECOValCount++;
            }
            if (objString) MEM_free(objString);
            if (zukenECOValue) MEM_free(zukenECOValue);
        }
        if (objType) MEM_free(objType);
    }

    if (invalidZukenECOValCount == 0)
        totalLen = 1;

    // --- Allocate buffer ---
    *invalidZukenECOValItems = (char*)MEM_alloc(totalLen);
    if (*invalidZukenECOValItems == NULL)
    {
        if (secObjTags) MEM_free(secObjTags);
        return PLM4_file_operation_failed;
    }
    (*invalidZukenECOValItems)[0] = '\0';

    // --- Second pass: fill buffer ---
    int currentCount = 0;
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        char* zukenECOValue = NULL;


        if (tc_strcmp(objType, "PLM4_Elec_DsgnRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Elec_ProjRevision") == 0)
        {
            if (zukenECOValue != NULL && zukenECOValue[0] != '\0' &&
                tc_strcmp(zukenECOValue, "RequestApproval") != 0)
            {
                char line[256];
                snprintf(line, sizeof(line), "  %d. %s - Current value: %s\n",
                    ++currentCount,
                    objString ? objString : "Unnamed",
                    zukenECOValue ? zukenECOValue : "Unknown");
                strcat(*invalidZukenECOValItems, line);
            }
            if (objString) MEM_free(objString);
            if (zukenECOValue) MEM_free(zukenECOValue);
        }
        if (objType) MEM_free(objType);
    }

    if (secObjTags) MEM_free(secObjTags);

    TC_write_syslog("Exiting GetInvalidZukenECOValItems function (two-pass), found %d items with invalid Zuken ECO values\n", currentCount);
    return ifail;
}

/*---------------------------------------------------------------------------
Function     : GetCheckedOutItems
Description  : Retrieves information about solution items that are checked out
               or have checked-out datasets
Input        : tag_t targetObj - The target object
               char** checkedOutItems - Buffer to store items that are checked out
Output       : char* checkedOutItems - Filled with formatted checked-out items info
Return       : ITK_ok on success else error number
---------------------------------------------------------------------------*/
int GetCheckedOutItems(tag_t targetObj, char** checkedOutItems)
{
    int ifail = ITK_ok;
    tag_t cmRelation = NULLTAG;
    tag_t* secObjTags = NULL;
    int secObjCount = 0;
    int checkedOutItemCount = 0;
    int totalLen = 1; // For null terminator

    TC_write_syslog("Entering GetCheckedOutItems function\n");

    // Find the CMHasSolutionItem relation type
    if (cmRelation == NULLTAG)
        return PLM4_invalid_type;

    // Find all secondary objects attached via this relation

    // --- First pass: calculate required buffer size ---
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        logical isCheckedOut = false;


        if (isCheckedOut)
        {
            int lineLen = snprintf(NULL, 0, "  %d. %s - Object is checked out\n",
                checkedOutItemCount + 1,
                objString ? objString : "Unnamed");
            totalLen += lineLen;
            checkedOutItemCount++;
        }

        // Check checked-out datasets
        tag_t specRelation = NULLTAG;
        tag_t* datasetObjs = NULL;
        int datasetCount = 0;
        if (specRelation != NULLTAG)
        {
            for (int j = 0; j < datasetCount; j++)
            {
                char* datasetName = NULL;
                logical datasetCheckedOut = false;
                if (datasetCheckedOut)
                {
                    if (!isCheckedOut && j == 0)
                    {
                        int lineLen = snprintf(NULL, 0, "  %d. %s - Dataset(s) checked out:\n",
                            checkedOutItemCount + 1,
                            objString ? objString : "Unnamed");
                        totalLen += lineLen;
                        checkedOutItemCount++;
                    }
                    int lineLen = snprintf(NULL, 0, "      - %s\n", datasetName ? datasetName : "Unnamed Dataset");
                    totalLen += lineLen;
                }
                if (datasetName) MEM_free(datasetName);
            }
            if (datasetObjs) MEM_free(datasetObjs);
        }

        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
    }

    // If no items, allocate minimal buffer
    if (checkedOutItemCount == 0)
        totalLen = 1;

    // --- Allocate buffer ---
    *checkedOutItems = (char*)MEM_alloc(totalLen);
    if (*checkedOutItems == NULL)
    {
        if (secObjTags) MEM_free(secObjTags);
        return PLM4_file_operation_failed;
    }
    (*checkedOutItems)[0] = '\0';

    // --- Second pass: fill buffer ---
    int currentCount = 0;
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        logical isCheckedOut = false;


        if (isCheckedOut)
        {
            char line[256];
            snprintf(line, sizeof(line), "  %d. %s - Object is checked out\n",
                ++currentCount,
                objString ? objString : "Unnamed");
            strcat(*checkedOutItems, line);
        }

        tag_t specRelation = NULLTAG;
        tag_t* datasetObjs = NULL;
        int datasetCount = 0;
        if (specRelation != NULLTAG)
        {
            for (int j = 0; j < datasetCount; j++)
            {
                char* datasetName = NULL;
                logical datasetCheckedOut = false;
                if (datasetCheckedOut)
                {
                    if (!isCheckedOut && j == 0)
                    {
                        char line[256];
                        snprintf(line, sizeof(line), "  %d. %s - Dataset(s) checked out:\n",
                            ++currentCount,
                            objString ? objString : "Unnamed");
                        strcat(*checkedOutItems, line);
                    }
                    char line[256];
                    snprintf(line, sizeof(line), "      - %s\n", datasetName ? datasetName : "Unnamed Dataset");
                    strcat(*checkedOutItems, line);
                }
                if (datasetName) MEM_free(datasetName);
            }
            if (datasetObjs) MEM_free(datasetObjs);
        }

        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
    }

    if (secObjTags) MEM_free(secObjTags);
    TC_write_syslog("Exiting GetCheckedOutItems function, found %d checked-out items\n", currentCount);
    return ifail;
}

/*---------------------------------------------------------------------------
Function     : GetDesignAuthorityMismatchedItems
Description  : Retrieves information about solution items where the design authority
               value doesn't match between the part revision and its linked design
Input        : tag_t targetObj - The target object
               char** designAuthorityMismatchItems - Buffer to store mismatched items
Output       : char* designAuthorityMismatchItems - Filled with formatted mismatched items info
Return       : ITK_ok on success else error number
---------------------------------------------------------------------------*/
int GetDesignAuthorityMismatchedItems(tag_t targetObj, char** designAuthorityMismatchItems)
{
    int ifail = ITK_ok;
    tag_t cmRelation = NULLTAG;
    tag_t* secObjTags = NULL;
    int secObjCount = 0;
    int mismatchCount = 0;
    int totalLen = 1; // For null terminator

    TC_write_syslog("Entering GetDesignAuthorityMismatchedItems function\n");

    // Find the CMHasSolutionItem relation type
    if (cmRelation == NULLTAG)
        return PLM4_invalid_type;

    // Find all secondary objects attached via this relation

    // Find the relation types needed for traversal
    tag_t isRepresentedByRelType = NULLTAG;
    tag_t ugPartFamilyLinkRelType = NULLTAG;

    if (isRepresentedByRelType == NULLTAG || ugPartFamilyLinkRelType == NULLTAG) {
        TC_write_syslog("ERROR: Could not find required relation types for design authority check\n");
        *designAuthorityMismatchItems = (char*)MEM_alloc(128);
        strcpy(*designAuthorityMismatchItems, "Design Authority Mismatches: Unable to check (relation types not found)\n");
        if (secObjTags) MEM_free(secObjTags);
        return PLM4_invalid_type;
    }

    // --- First pass: calculate required buffer size ---
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        char* partDesignAuthority = NULL;


        if (objType && tc_strcmp(objType, "PLM4_PartRevision") == 0)
        {

            tag_t* primaryObjects1 = NULL;
            int primaryCount1 = 0;

            if (primaryCount1 > 0)
            {
                tag_t* secondaryObjects = NULL;
                int secondaryCount = 0;

                if (secondaryCount > 0)
                {
                    tag_t* primaryObjects2 = NULL;
                    int primaryCount2 = 0;

                    if (primaryCount2 > 0)
                    {
                        char* designRevDesignAuthority = NULL;

                        if ((partDesignAuthority && designRevDesignAuthority) &&
                            (tc_strcmp(partDesignAuthority, designRevDesignAuthority) != 0))
                        {
                            int lineLen = snprintf(NULL, 0, "  %d. %s - Child Part Revision Design Authority: %s, Parent Part Revision Design Authority: %s\n",
                                mismatchCount + 1,
                                objString ? objString : "Unnamed",
                                partDesignAuthority ? partDesignAuthority : "Empty",
                                designRevDesignAuthority ? designRevDesignAuthority : "Empty");
                            totalLen += lineLen;
                            mismatchCount++;
                        }
                        if (designRevDesignAuthority) MEM_free(designRevDesignAuthority);
                    }
                    if (primaryObjects2) MEM_free(primaryObjects2);
                }
                if (secondaryObjects) MEM_free(secondaryObjects);
            }
            if (primaryObjects1) MEM_free(primaryObjects1);
        }
        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
        if (partDesignAuthority) MEM_free(partDesignAuthority);
    }

    if (mismatchCount == 0)
        totalLen = 1;

    // --- Allocate buffer ---
    *designAuthorityMismatchItems = (char*)MEM_alloc(totalLen);
    if (*designAuthorityMismatchItems == NULL)
    {
        if (secObjTags) MEM_free(secObjTags);
        return PLM4_file_operation_failed;
    }
    (*designAuthorityMismatchItems)[0] = '\0';

    // --- Second pass: fill buffer ---
    int currentCount = 0;
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        char* partDesignAuthority = NULL;


        if (objType && tc_strcmp(objType, "PLM4_PartRevision") == 0)
        {

            tag_t* primaryObjects1 = NULL;
            int primaryCount1 = 0;

            if (primaryCount1 > 0)
            {
                tag_t* secondaryObjects = NULL;
                int secondaryCount = 0;

                if (secondaryCount > 0)
                {
                    tag_t* primaryObjects2 = NULL;
                    int primaryCount2 = 0;

                    if (primaryCount2 > 0)
                    {
                        char* designRevDesignAuthority = NULL;

                        if ((partDesignAuthority && designRevDesignAuthority) &&
                            (tc_strcmp(partDesignAuthority, designRevDesignAuthority) != 0))
                        {
                            char line[512];
                            snprintf(line, sizeof(line), "  %d. %s - Child Part Revision Design Authority: %s, Parent Part Revision Design Authority: %s\n",
                                ++currentCount,
                                objString ? objString : "Unnamed",
                                partDesignAuthority ? partDesignAuthority : "Empty",
                                designRevDesignAuthority ? designRevDesignAuthority : "Empty");
                            strcat(*designAuthorityMismatchItems, line);
                        }
                        if (designRevDesignAuthority) MEM_free(designRevDesignAuthority);
                    }
                    if (primaryObjects2) MEM_free(primaryObjects2);
                }
                if (secondaryObjects) MEM_free(secondaryObjects);
            }
            if (primaryObjects1) MEM_free(primaryObjects1);
        }
        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
        if (partDesignAuthority) MEM_free(partDesignAuthority);
    }

    if (secObjTags) MEM_free(secObjTags);

    TC_write_syslog("Exiting GetDesignAuthorityMismatchedItems function, found %d design authority mismatches\n", currentCount);
    return ifail;
}

/*---------------------------------------------------------------------------
Function     : CheckItemsKTGClassified
Description  : Checks if mechanical design revisions have proper KTG classification
Input        : tag_t targetObj - The target object
               char** ktgClassificationItems - Buffer to store items without proper KTG classification
Output       : char* ktgClassificationItems - Filled with formatted items info
Return       : ITK_ok on success else error number
---------------------------------------------------------------------------*/
int CheckItemsKTGClassified(tag_t targetObj, char** ktgClassificationItems)
{
    int ifail = ITK_ok;
    tag_t cmRelation = NULLTAG;
    tag_t* secObjTags = NULL;
    int secObjCount = 0;
    int unclassifiedItemCount = 0;
    int totalLen = 1; // For null terminator

    TC_write_syslog("Entering CheckItemsKTGClassified function (two-pass)\n");

    // Find the CMHasSolutionItem relation type
    if (cmRelation == NULLTAG) {
        TC_write_syslog("ERROR: Could not find CMHasSolutionItem relation type\n");
        return PLM4_invalid_type;
    }

    // Find all secondary objects attached via this relation

    // Find the TC_Is_Represented_By relation type
    tag_t isRepresentedByRel = NULLTAG;

    // Find the IMAN_classification relation type
    tag_t classificationRel = NULLTAG;

    if (isRepresentedByRel == NULLTAG || classificationRel == NULLTAG) {
        TC_write_syslog("ERROR: Could not find required relation types\n");
        *ktgClassificationItems = (char*)MEM_alloc(128);
        strcpy(*ktgClassificationItems, "KTG Classification Missing: Error finding relation types\n");
        if (secObjTags) MEM_free(secObjTags);
        return PLM4_invalid_type;
    }

    // --- First pass: calculate required buffer size ---
    for (int i = 0; i < secObjCount; i++) {
        char* objType = NULL;
        char* objString = NULL;


        if (tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Elec_DsgnRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Elec_ProjRevision") == 0)
        {
            tag_t* representedByObjects = NULL;
            int representedByCount = 0;

            if (representedByCount == 0) {
                int lineLen = snprintf(NULL, 0, "  %d. %s - No Part Connected\n",
                    unclassifiedItemCount + 1,
                    objString ? objString : "Unnamed");
                totalLen += lineLen;
                unclassifiedItemCount++;
            }
            else {
                bool hasClassification = false;
                for (int j = 0; j < representedByCount && !hasClassification; j++) {
                    tag_t* classificationObjects = NULL;
                    int classificationCount = 0;
                    if (classificationCount > 0) {
                        char* ktgFullName = NULL;
                        if (ktgFullName && ktgFullName[0] != '\0') {
                            hasClassification = true;
                        }
                        if (ktgFullName) MEM_free(ktgFullName);
                    }
                    if (classificationObjects) MEM_free(classificationObjects);
                }
                if (!hasClassification) {
                    int lineLen = snprintf(NULL, 0, "  %d. %s - Missing KTG classification\n",
                        unclassifiedItemCount + 1,
                        objString ? objString : "Unnamed");
                    totalLen += lineLen;
                    unclassifiedItemCount++;
                }
                if (representedByObjects) MEM_free(representedByObjects);
            }
        }
        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
    }

    if (unclassifiedItemCount == 0)
        totalLen = 1;

    // --- Allocate buffer ---
    *ktgClassificationItems = (char*)MEM_alloc(totalLen);
    if (*ktgClassificationItems == NULL) {
        if (secObjTags) MEM_free(secObjTags);
        return PLM4_file_operation_failed;
    }
    (*ktgClassificationItems)[0] = '\0';

    // --- Second pass: fill buffer ---
    int currentCount = 0;
    for (int i = 0; i < secObjCount; i++) {
        char* objType = NULL;
        char* objString = NULL;


        if (tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Elec_DsgnRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Elec_ProjRevision") == 0)
        {
            tag_t* representedByObjects = NULL;
            int representedByCount = 0;

            if (representedByCount == 0) {
                char line[256];
                snprintf(line, sizeof(line), "  %d. %s - No Part Connected\n",
                    ++currentCount,
                    objString ? objString : "Unnamed");
                strcat(*ktgClassificationItems, line);
            }
            else {
                bool hasClassification = false;
                for (int j = 0; j < representedByCount && !hasClassification; j++) {
                    tag_t* classificationObjects = NULL;
                    int classificationCount = 0;
                    if (classificationCount > 0) {
                        char* ktgFullName = NULL;
                        if (ktgFullName && ktgFullName[0] != '\0') {
                            hasClassification = true;
                        }
                        if (ktgFullName) MEM_free(ktgFullName);
                    }
                    if (classificationObjects) MEM_free(classificationObjects);
                }
                if (!hasClassification) {
                    char line[256];
                    snprintf(line, sizeof(line), "  %d. %s - Missing KTG classification\n",
                        ++currentCount,
                        objString ? objString : "Unnamed");
                    strcat(*ktgClassificationItems, line);
                }
                if (representedByObjects) MEM_free(representedByObjects);
            }
        }
        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
    }

    if (secObjTags) MEM_free(secObjTags);

    TC_write_syslog("Exiting CheckItemsKTGClassified function (two-pass), found %d items without KTG classification\n", currentCount);
    return ifail;
}

/*---------------------------------------------------------------------------
Function     : CheckPartsInSubVersionWF
Description  : Checks if any part revisions are in a workflow process whose name contains "Subversion"
Input        : tag_t targetObj - The target object
               char** partsInSubVersionWF - Buffer to store items found in Subversion workflow
Output       : char* partsInSubVersionWF - Filled with formatted items info
Return       : ITK_ok on success else error number
---------------------------------------------------------------------------*/
int CheckPartsInSubVersionWF(tag_t targetObj, char** partsInSubVersionWF)
{
    int ifail = ITK_ok;
    tag_t cmRelation = NULLTAG;
    tag_t* secObjTags = NULL;
    int secObjCount = 0;
    int foundCount = 0;
    int totalLen = 1; // For null terminator

    TC_write_syslog("Entering CheckPartsInSubVersionWF function (two-pass)\n");

    // Find the CMHasSolutionItem relation type
    if (cmRelation == NULLTAG) {
        TC_write_syslog("ERROR: Could not find CMHasSolutionItem relation type\n");
        return PLM4_invalid_type;
    }

    // Find all secondary objects attached via this relation

    // --- First pass: calculate required buffer size ---
    for (int i = 0; i < secObjCount; i++) {
        char* objType = NULL;
        char* objString = NULL;


        if (tc_strcmp(objType, "PLM4_PartRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Stand_PartRevision") == 0 ||
            tc_strcmp(objType, "PLM4_NP_PartRevision") == 0)
        {

            int wfCount = 0;
            tag_t* wfTags = NULL;

            for (int j = 0; j < wfCount; j++) {
                char* wfName = NULL;

                if (wfName && tc_strstr(wfName, "Subversion") != NULL) {
                    int lineLen = snprintf(NULL, 0, "  %d. %s - Workflow: %s\n",
                        foundCount + 1,
                        objString ? objString : "Unnamed",
                        wfName ? wfName : "Unknown WF");
                    totalLen += lineLen;
                    foundCount++;
                }

                if (wfName) MEM_free(wfName);
            }

            if (wfTags) MEM_free(wfTags);
        }

        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
    }

    if (foundCount == 0)
        totalLen = 1;

    // --- Allocate buffer ---
    *partsInSubVersionWF = (char*)MEM_alloc(totalLen);
    if (*partsInSubVersionWF == NULL) {
        if (secObjTags) MEM_free(secObjTags);
        return PLM4_file_operation_failed;
    }
    (*partsInSubVersionWF)[0] = '\0';

    // --- Second pass: fill buffer ---
    int currentCount = 0;
    for (int i = 0; i < secObjCount; i++) {
        char* objType = NULL;
        char* objString = NULL;


        if (tc_strcmp(objType, "PLM4_PartRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Stand_PartRevision") == 0 ||
            tc_strcmp(objType, "PLM4_NP_PartRevision") == 0)
        {

            int wfCount = 0;
            tag_t* wfTags = NULL;

            for (int j = 0; j < wfCount; j++) {
                char* wfName = NULL;

                if (wfName && tc_strstr(wfName, "Subversion") != NULL) {
                    char line[256];
                    snprintf(line, sizeof(line), "  %d. %s - Workflow: %s\n",
                        ++currentCount,
                        objString ? objString : "Unnamed",
                        wfName ? wfName : "Unknown WF");
                    strcat(*partsInSubVersionWF, line);
                }

                if (wfName) MEM_free(wfName);
            }

            if (wfTags) MEM_free(wfTags);
        }

        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
    }

    if (secObjTags) MEM_free(secObjTags);

    TC_write_syslog("Exiting CheckPartsInSubVersionWF function (two-pass), found %d items in Subversion workflow\n", currentCount);
    return ifail;
}

/*Function to check the all previous revision for given statuses ,
if any previous revision found same value as given status then return yes */
bool preCheckIfPrevRevIsInValidStatus(tag_t obj, const char* releaseStatus) {

    int iFail = ITK_ok;

    /*Getting the Item id from the BL*/
    char* cpItemID = NULL;

    /*Getting the Object Type from the BL*/
    char* objectType = NULL;

    const char* objType = NULL;

    if (tc_strcasecmp(objectType, "PLM4_Elec_DsgnRevision") == 0) {
        objType = "PLM4_Elec_Dsgn";
    }
    if (tc_strcasecmp(objectType, "PLM4_Mech_DsgnRevision") == 0) {
        objType = "PLM4_Mech_Dsgn";
    }
    if (tc_strcasecmp(objectType, "PLM4_Std_DsgnRevision") == 0) {
        objType = "PLM4_Std_Dsgn";
    }
    if (tc_strcasecmp(objectType, "PLM4_Elec_ProjRevision") == 0) {
        objType = "PLM4_Elec_Proj";
    }



    /*Searching the Item ID as there is no direct way to do so....*/
    int iSearchItems = 0;
    tag_t* tpSearchItemsTags = NULL;
    const char* cpSearchNames[2] = { "item_id","object_type" };
    const char* cpSearchValues[2] = { cpItemID,objType };




    /*Listing all the revision attached to the item.*/
    int iRevCount = 0;
    tag_t* tpRevList = NULL;


    bool statusValid = false;
    /*Checking if any of the previous revision with given status*/
    if (iRevCount > 1) {
        for (int i = 0; i < iRevCount; i++) {

            /*Asking the release status*/
            int iStatuses = 0;
            tag_t* tpStatuses = NULL;

            iFail = WSOM_ask_release_status_list(tpRevList[i], &iStatuses, &tpStatuses);

            char* error_text;
            iFail = EMH_ask_error_text(iFail, &error_text);

            for (int ii = 0; ii < iStatuses; ii++)
            {
                /*Asking the name of the status*/
                char* name = NULL;

                /*comparing the status of the obj.....*/
                if (tc_strcmp(name, releaseStatus) == 0) {
                    statusValid = true;
                }


                SAFE_SM_FREE(name);
            }

            SAFE_SM_FREE(tpStatuses);
        }

	}
	
   
    SAFE_SM_FREE(tpRevList);

    return statusValid;

}
/*---------------------------------------------------------------------------
Function     : GetOutdatedUGPartItems
Description  : Two-pass collector detecting mechanical design solution items
               whose NX drawing dataset(s) (UGPART) are older than their model
               dataset(s) (UGMASTER). Logic:
                 1) Gather solution items (CMHasSolutionItem) or treat target if it
                    is itself a PLM4_Mech_DsgnRevision.
                 2) For each PLM4_Mech_DsgnRevision list IMAN_specification datasets.
                 3) Compute modelMaxDate = newest last_mod_date among UGMASTER
                    dataset first "UGPART" named reference(s).
                 4) For every UGPART dataset compare its first "UGPART" named
                    reference last_mod_date; if older than modelMaxDate record:
                       "  <n>. <object_string> - UGPART outdated compared to UGMASTER"
Output       : Allocated buffer (empty string if no issues).
Return       : ITK_ok or PLM4_* / ITK error.
---------------------------------------------------------------------------*/
int GetOutdatedUGPartItems(tag_t targetObj, char** outdatedUGPartItems)
{
    int ifail = ITK_ok;
    if (outdatedUGPartItems == NULL)
        return PLM4_invalid_type;

    tag_t cmRel = NULLTAG;
    tag_t specRel = NULLTAG;
    tag_t* solnItems = NULL;
    int solnCount = 0;
    int issueCount = 0;
    int totalLen = 1; /* null terminator */

    TC_write_syslog("Entering GetOutdatedUGPartItems function (two-pass)\n");

    if (specRel == NULLTAG) return PLM4_invalid_type;

    char* targetType = NULL;

    logical singleMode = FALSE;
    if (targetType && tc_strcasecmp(targetType, "PLM4_Mech_DsgnRevision") == 0)
    {
        singleMode = TRUE;
        solnCount = 1;
        solnItems = (tag_t*)MEM_alloc(sizeof(tag_t));
        if (!solnItems) { if (targetType) MEM_free(targetType); return PLM4_file_operation_failed; }
        solnItems[0] = targetObj;
    }
    else
    {
        if (cmRel == NULLTAG) { if (targetType) MEM_free(targetType); return PLM4_invalid_type; }
    }

    if (solnCount == 0)
    {
        *outdatedUGPartItems = (char*)MEM_alloc(1);
        if (!*outdatedUGPartItems) { if (solnItems) MEM_free(solnItems); if (targetType) MEM_free(targetType); return PLM4_file_operation_failed; }
        (*outdatedUGPartItems)[0] = '\0';
        if (solnItems) MEM_free(solnItems);
        if (targetType) MEM_free(targetType);
        TC_write_syslog("GetOutdatedUGPartItems: No solution items\n");
        return ITK_ok;
    }

    /* -------- First Pass -------- */
    for (int i = 0; i < solnCount; ++i)
    {
        char* solType = NULL;
        if (solType && tc_strcmp(solType, "PLM4_Mech_DsgnRevision") == 0)
        {
            int specCount = 0;
            tag_t* specObjs = NULL;
            ifail = GRM_list_secondary_objects_only(solnItems[i], specRel, &specCount, &specObjs);
            if (ifail != ITK_ok) { if (specObjs) MEM_free(specObjs); if (solType) MEM_free(solType); continue; }

            date_t modelMaxDate;
            logical haveModelDate = FALSE;

            /* Collect max model date from UGMASTER datasets */
            for (int s = 0; s < specCount; ++s)
            {
                tag_t dsTypeTag = NULLTAG;
                char* dsTypeName = NULL;
                if (AE_ask_dataset_datasettype(specObjs[s], &dsTypeTag) != ITK_ok) continue;
                if (AE_ask_datasettype_name2(dsTypeTag, &dsTypeName) != ITK_ok) { if (dsTypeName) MEM_free(dsTypeName); continue; }

                if (dsTypeName && tc_strcasecmp(dsTypeName, "UGMASTER") == 0)
                {
                    int nRefs = 0; tag_t* refTags = NULL;
                    if (AE_ask_all_dataset_named_refs2(specObjs[s], "UGPART", &nRefs, &refTags) == ITK_ok &&
                        nRefs > 0 && refTags[0] != NULLTAG)
                    {
                        date_t d;
                        if (AOM_ask_value_date(refTags[0], "last_mod_date", &d) == ITK_ok)
                        {
                            if (!haveModelDate) { modelMaxDate = d; haveModelDate = TRUE; }
                            else
                            {
                                int cmp = 0;
                                if (POM_compare_dates(modelMaxDate, d, &cmp) == ITK_ok && cmp < 0)
                                    modelMaxDate = d;
                            }
                        }
                    }
                    if (refTags) MEM_free(refTags);
                }
                if (dsTypeName) MEM_free(dsTypeName);
            }

            if (haveModelDate)
            {
                for (int s = 0; s < specCount; ++s)
                {
                    tag_t dsTypeTag = NULLTAG;
                    char* dsTypeName = NULL;
                    if (AE_ask_dataset_datasettype(specObjs[s], &dsTypeTag) != ITK_ok) continue;
                    if (AE_ask_datasettype_name2(dsTypeTag, &dsTypeName) != ITK_ok) { if (dsTypeName) MEM_free(dsTypeName); continue; }

                    if (dsTypeName && tc_strcasecmp(dsTypeName, "UGPART") == 0)
                    {
                        int nRefs = 0; tag_t* refTags = NULL;
                        if (AE_ask_all_dataset_named_refs2(specObjs[s], "UGPART", &nRefs, &refTags) == ITK_ok &&
                            nRefs > 0 && refTags[0] != NULLTAG)
                        {
                            date_t drwDate;
                            if (AOM_ask_value_date(refTags[0], "last_mod_date", &drwDate) == ITK_ok)
                            {
                                int cmp = 0;
                                if (POM_compare_dates(drwDate, modelMaxDate, &cmp) == ITK_ok && cmp < 0)
                                {
                                    char* designStr = NULL;
                                    AOM_ask_value_string(solnItems[i], "object_string", &designStr);
                                    int lineLen = snprintf(NULL, 0, "  %d. %s - UGPART outdated compared to UGMASTER\n",
                                        issueCount + 1,
                                        designStr ? designStr : "Unknown");
                                    totalLen += lineLen;
                                    issueCount++;
                                    if (designStr) MEM_free(designStr);
                                }
                            }
                        }
                        if (refTags) MEM_free(refTags);
                    }
                    if (dsTypeName) MEM_free(dsTypeName);
                }
            }

            if (specObjs) MEM_free(specObjs);
        }
        if (solType) MEM_free(solType);
    }

    if (issueCount == 0)
        totalLen = 1;

    *outdatedUGPartItems = (char*)MEM_alloc(totalLen);
    if (!*outdatedUGPartItems)
    {
        if (solnItems) MEM_free(solnItems);
        if (targetType) MEM_free(targetType);
        return PLM4_file_operation_failed;
    }
    (*outdatedUGPartItems)[0] = '\0';

    /* -------- Second Pass -------- */
    if (issueCount > 0)
    {
        int currentCount = 0;
        for (int i = 0; i < solnCount; ++i)
        {
            char* solType = NULL;
            if (solType && tc_strcmp(solType, "PLM4_Mech_DsgnRevision") == 0)
            {
                int specCount = 0;
                tag_t* specObjs = NULL;
                if (GRM_list_secondary_objects_only(solnItems[i], specRel, &specCount, &specObjs) != ITK_ok)
                {
                    if (solType) MEM_free(solType); continue;
                }

                date_t modelMaxDate;
                logical haveModelDate = FALSE;

                for (int s = 0; s < specCount; ++s)
                {
                    tag_t dsTypeTag = NULLTAG;
                    char* dsTypeName = NULL;
                    if (AE_ask_dataset_datasettype(specObjs[s], &dsTypeTag) != ITK_ok) continue;
                    if (AE_ask_datasettype_name2(dsTypeTag, &dsTypeName) != ITK_ok) { if (dsTypeName) MEM_free(dsTypeName); continue; }
                    if (dsTypeName && tc_strcasecmp(dsTypeName, "UGMASTER") == 0)
                    {
                        int nRefs = 0; tag_t* refTags = NULL;
                        if (AE_ask_all_dataset_named_refs2(specObjs[s], "UGPART", &nRefs, &refTags) == ITK_ok &&
                            nRefs > 0 && refTags[0] != NULLTAG)
                        {
                            date_t d;
                            if (AOM_ask_value_date(refTags[0], "last_mod_date", &d) == ITK_ok)
                            {
                                if (!haveModelDate) { modelMaxDate = d; haveModelDate = TRUE; }
                                else
                                {
                                    int cmp = 0;
                                    if (POM_compare_dates(modelMaxDate, d, &cmp) == ITK_ok && cmp < 0)
                                        modelMaxDate = d;
                                }
                            }
                        }
                        if (refTags) MEM_free(refTags);
                    }
                    if (dsTypeName) MEM_free(dsTypeName);
                }

                if (haveModelDate)
                {
                    for (int s = 0; s < specCount; ++s)
                    {
                        tag_t dsTypeTag = NULLTAG;
                        char* dsTypeName = NULL;
                        if (AE_ask_dataset_datasettype(specObjs[s], &dsTypeTag) != ITK_ok) continue;
                        if (AE_ask_datasettype_name2(dsTypeTag, &dsTypeName) != ITK_ok) { if (dsTypeName) MEM_free(dsTypeName); continue; }

                        if (dsTypeName && tc_strcasecmp(dsTypeName, "UGPART") == 0)
                        {
                            int nRefs = 0; tag_t* refTags = NULL;
                            if (AE_ask_all_dataset_named_refs2(specObjs[s], "UGPART", &nRefs, &refTags) == ITK_ok &&
                                nRefs > 0 && refTags[0] != NULLTAG)
                            {
                                date_t drwDate;
                                if (AOM_ask_value_date(refTags[0], "last_mod_date", &drwDate) == ITK_ok)
                                {
                                    int cmp = 0;
                                    if (POM_compare_dates(drwDate, modelMaxDate, &cmp) == ITK_ok && cmp < 0)
                                    {
                                        char* designStr = NULL;
                                        AOM_ask_value_string(solnItems[i], "object_string", &designStr);
                                        char line[512];
                                        snprintf(line, sizeof(line), "  %d. %s - UGPART outdated compared to UGMASTER\n",
                                            ++currentCount,
                                            designStr ? designStr : "Unknown");
                                        strcat(*outdatedUGPartItems, line);
                                        if (designStr) MEM_free(designStr);
                                    }
                                }
                            }
                            if (refTags) MEM_free(refTags);
                        }
                        if (dsTypeName) MEM_free(dsTypeName);
                    }
                }

                if (specObjs) MEM_free(specObjs);
            }
            if (solType) MEM_free(solType);
        }
    }

    if (solnItems) MEM_free(solnItems);
    if (targetType) MEM_free(targetType);

    TC_write_syslog("Exiting GetOutdatedUGPartItems function (two-pass), found %d outdated drawings\n", issueCount);
    return ifail;
}
/*---------------------------------------------------------------------------
Function     : checkForReplacePartNumOrRawPartNumExist
Description  : Two-pass collector (style mirrors GetEmptyDescriptionItems) that
               verifies referenced raw / replace part numbers on ECO solution
               design revisions point to existing PLM4_PartRevision objects.

Logic       :
  1. Traverse solution items via CMHasSolutionItem.
  2. For each solution item:
       Case 1: Type = PLM4_Mech_DsgnRevision
         - plm4_raw_part_number  (if non-empty)  -> must resolve to PartRevision
         - plm4_replace_part_number (if non-empty) -> must resolve likewise
       Case 2: Type = PLM4_Elec_DsgnRevision
         - plm4_replace_part_number only
     For each missing referenced Part Revision, record a numbered line:
         "  <n>. <design object_string> - Missing PartRevision for <attr>: <value>"
  3. Returns allocated buffer (empty string if none). Caller must MEM_free.

Input       : targetObj (ECO Revision or object holding solution items)
Output      : missingRefPartItems (allocated buffer with issue lines or "")
Return      : ITK_ok or first error encountered

Dependencies: External helper
    int findSearchObjectType(const char* typeName,
                             const char* itemId,
                             tag_t* foundTag);
---------------------------------------------------------------------------*/
extern int findSearchObjectType(const char* typeName, const char* itemId, tag_t* foundTag);

int findSearchObjectType(const char* typeName, const char* itemId, tag_t* foundTag)
{
    int ifail = ITK_ok;
    *foundTag = NULLTAG;
    if (typeName == NULL || itemId == NULL || foundTag == NULL)
        return PLM4_invalid_type;
    int searchCount = 0;
    tag_t* searchTags = NULL;
    const char* searchNames[2] = { "item_id", "object_type" };
    const char* searchValues[2] = { itemId, typeName };
    if (searchCount > 0 && searchTags != NULL)
        *foundTag = searchTags[0];
    if (searchTags) MEM_free(searchTags);
	return ifail;
}
int checkForReplacePartNumOrRawPartNumExist(tag_t targetObj, char** missingRefPartItems)
{
    int ifail = ITK_ok;
    tag_t cmRelation = NULLTAG;
    tag_t* solnItems = NULL;
    int solnCount = 0;
    int issueCount = 0;
    int totalLen = 1; /* for null terminator */

    if (missingRefPartItems == NULL)
        return PLM4_invalid_type;

    TC_write_syslog("Entering checkForReplacePartNumOrRawPartNumExist function (two-pass)\n");

    /* Locate relation type */
    if (cmRelation == NULLTAG)
        return PLM4_invalid_type;

    /* Collect solution items */

    /* ---------------- First Pass ---------------- */
    for (int i = 0; i < solnCount; ++i)
    {
        char* objType = NULL;
        char* objString = NULL;

        if (objType && tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0)
        {
            char* rawNum = NULL;
            char* repNum = NULL;
            AOM_ask_value_string(solnItems[i], "plm4_raw_part_number", &rawNum);
            if (rawNum && rawNum[0] != '\0')
            {
                tag_t found = NULLTAG;
                int sr = findSearchObjectType("PLM4_Part", rawNum, &found);
                if (sr != ITK_ok || found == NULLTAG)
                {
                    int lineLen = snprintf(NULL, 0, "  %d. %s - Missing PartRevision for Raw Part Number: %s\n",
                        issueCount + 1,
                        objString ? objString : "Unnamed",
                        rawNum);
                    totalLen += lineLen;
                    issueCount++;
                }
            }
            AOM_ask_value_string(solnItems[i], "plm4_replace_part_number", &repNum);
            if (repNum && repNum[0] != '\0')
            {
                tag_t found2 = NULLTAG;
                int sr2 = findSearchObjectType("PLM4_Part", repNum, &found2);
                if (sr2 != ITK_ok || found2 == NULLTAG)
                {
                    int lineLen = snprintf(NULL, 0, "  %d. %s - Missing PartRevision for Replace Part Number: %s\n",
                        issueCount + 1,
                        objString ? objString : "Unnamed",
                        repNum);
                    totalLen += lineLen;
                    issueCount++;
                }
            }
            if (rawNum) MEM_free(rawNum);
            if (repNum) MEM_free(repNum);
        }
        else if (objType && tc_strcmp(objType, "PLM4_Elec_DsgnRevision") == 0)
        {
            char* repNum = NULL;
            AOM_ask_value_string(solnItems[i], "plm4_replace_part_number", &repNum);
            if (repNum && repNum[0] != '\0')
            {
                tag_t found3 = NULLTAG;
                int sr3 = findSearchObjectType("PLM4_Part", repNum, &found3);
                if (sr3 != ITK_ok || found3 == NULLTAG)
                {
                    int lineLen = snprintf(NULL, 0, "  %d. %s - Missing PartRevision for Replace Part Number: %s\n",
                        issueCount + 1,
                        objString ? objString : "Unnamed",
                        repNum);
                    totalLen += lineLen;
                    issueCount++;
                }
            }
            if (repNum) MEM_free(repNum);
        }

        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
    }

    if (issueCount == 0)
        totalLen = 1;

    /* Allocate buffer */
    *missingRefPartItems = (char*)MEM_alloc(totalLen);
    if (*missingRefPartItems == NULL)
    {
        if (solnItems) MEM_free(solnItems);
        return PLM4_file_operation_failed;
    }
    (*missingRefPartItems)[0] = '\0';

    /* ---------------- Second Pass ---------------- */
    if (issueCount > 0)
    {
        int currentCount = 0;
        for (int i = 0; i < solnCount; ++i)
        {
            char* objType = NULL;
            char* objString = NULL;

            if (objType && tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0)
            {
                char* rawNum = NULL;
                char* repNum = NULL;
                AOM_ask_value_string(solnItems[i], "plm4_raw_part_number", &rawNum);
                if (rawNum && rawNum[0] != '\0')
                {
                    tag_t found = NULLTAG;
                    int sr = findSearchObjectType("PLM4_Part", rawNum, &found);
                    if (sr != ITK_ok || found == NULLTAG)
                    {
                        char line[512];
                        snprintf(line, sizeof(line), "  %d. %s - Missing PartRevision for Raw Part Number: %s\n",
                            ++currentCount,
                            objString ? objString : "Unnamed",
                            rawNum);
                        strcat(*missingRefPartItems, line);
                    }
                }
                AOM_ask_value_string(solnItems[i], "plm4_replace_part_number", &repNum);
                if (repNum && repNum[0] != '\0')
                {
                    tag_t found2 = NULLTAG;
                    int sr2 = findSearchObjectType("PLM4_Part", repNum, &found2);
                    if (sr2 != ITK_ok || found2 == NULLTAG)
                    {
                        char line[512];
                        snprintf(line, sizeof(line), "  %d. %s - Missing PartRevision for Replace Part Number: %s\n",
                            ++currentCount,
                            objString ? objString : "Unnamed",
                            repNum);
                        strcat(*missingRefPartItems, line);
                    }
                }
                if (rawNum) MEM_free(rawNum);
                if (repNum) MEM_free(repNum);
            }
            else if (objType && tc_strcmp(objType, "PLM4_Elec_DsgnRevision") == 0)
            {
                char* repNum = NULL;
                AOM_ask_value_string(solnItems[i], "plm4_replace_part_number", &repNum);
                if (repNum && repNum[0] != '\0')
                {
                    tag_t found3 = NULLTAG;
                    int sr3 = findSearchObjectType("PLM4_Part", repNum, &found3);
                    if (sr3 != ITK_ok || found3 == NULLTAG)
                    {
                        char line[512];
                        snprintf(line, sizeof(line), "  %d. %s - Missing PartRevision for Replace Part Number: %s\n",
                            ++currentCount,
                            objString ? objString : "Unnamed",
                            repNum);
                        strcat(*missingRefPartItems, line);
                    }
                }
                if (repNum) MEM_free(repNum);
            }

            if (objType) MEM_free(objType);
            if (objString) MEM_free(objString);
        }
    }

    if (solnItems) MEM_free(solnItems);

    TC_write_syslog("Exiting checkForReplacePartNumOrRawPartNumExist function (two-pass), missing references: %d\n", issueCount);
    return ITK_ok;
}

/*---------------------------------------------------------------------------
Function     : checkForUpdatedWeightChecks
Description  : Two-pass collector (pattern mirrors GetEmptyDescriptionItems /
               checkForReplacePartNumOrRawPartNumExist) that inspects ECO
               solution items (via CMHasSolutionItem) for missing weight
               related values.

               For design revisions (PLM4_Mech_DsgnRevision,
                                      PLM4_Std_DsgnRevision,
                                      PLM4_Elec_DsgnRevision):
                   - If checkDesignWeightEmpty()       returns true -> report
                   - If checkCalculatedWeightEmpty()   returns true -> report

               For part revisions (PLM4_PartRevision,
                                   PLM4_Stand_PartRevision,
                                   PLM4_NP_PartRevision):
                   - If checkNetWeightEmpty()          returns true -> report

               Each missing value generates a numbered line appended to the
               output buffer in the form:
                 "  <n>. <object_string> - <Issue> (item_id=<id>, rev=<rev>)"

Input        : tag_t  targetObj                - ECO revision (or object holding solution items)
               char **updatedWeightCheckItems  - OUT allocated buffer ("" if none)
Output       : *updatedWeightCheckItems must be freed by caller with MEM_free
Return       : ITK_ok on success else error number
---------------------------------------------------------------------------*/

bool checkCalculatedWeightEmpty(tag_t objTag)
{
    TC_write_syslog("\n\t Inside checkCalculatedWeightEmpty \n");
    bool bWeightControl = false;
    if (bWeightControl)
    {
        char* cCalcWeight = NULL;
        if ((tc_strcmp(cCalcWeight, "") == 0) || (tc_strcmp(cCalcWeight, NULL) == 0))
        {
            int ByPassFlag = 0;
            int n_child = 0;
            tag_t* tValueTags = NULL;
            for (int ii = 0; ii < n_child; ii++)
            {
                char* cPartType = NULL;
                if (tc_strcmp(cPartType, "PLM4_PartRevision") == 0 || tc_strcmp(cPartType, "PLM4_Stand_PartRevision") == 0 || tc_strcmp(cPartType, "PLM4_NP_PartRevision") == 0)
                {
                    char* cOnlyDrwg = NULL;
                    char* cMMT = NULL;
                    if (tc_strcmp(cOnlyDrwg, "Yes") == 0 || tc_strcmp(cMMT, "ZMAT") == 0)
                    {// No need to validate Calculated Weight
                        ByPassFlag = 1;
                    }
                }
            }
            MEM_free(tValueTags);
            if (ByPassFlag == 0)
            {
                char* cDesignId = NULL;
                char* cDesignRevId = NULL;

                TC_write_syslog("\n\t --> Calculated weight is blank on Design Revision [%s;%s]", cDesignId, cDesignRevId);

                return true;
            }
        }
    }
	return false;
}
bool checkNetWeightEmpty(tag_t objTag)
{

    TC_write_syslog("\n\t Enter  --> checkNetWeightEmpty\n");
    // Find the relation types needed for traversal
    tag_t isRepresentedByRelType = NULLTAG;
    
    

    if (isRepresentedByRelType == NULLTAG ) {
        TC_write_syslog("ERROR: Could not find required relation types for Net Weight check\n");
        
        TC_write_syslog( "checkNetWeightEmpty: Unable to check (relation types not found)\n");
        
        return false;
    }
    tag_t* primaryObjects1 = NULL;
    int primaryCount1 = 0;
	if (primaryCount1 == 0 && primaryObjects1 == NULL) {


		char* cNetWeight = NULL;
		if ((tc_strcmp(cNetWeight, "") == 0) || (tc_strcmp(cNetWeight, NULL) == 0))
		{
			int ByPassFlag = 0;
			char* cOnlyDrwg = NULL;
			char* cMMT = NULL;
			if (tc_strcmp(cOnlyDrwg, "Yes") == 0 || tc_strcmp(cMMT, "ZMAT") == 0)
			{// No need to validate Net Weight
				ByPassFlag = 1;
			}
			
			if (ByPassFlag == 0)
			{
				char* cPartId = NULL;
				char* cPartRevId = NULL;

				TC_write_syslog("\n\t --> Net weight is blank on Part Revision [%s;%s]", cPartId, cPartRevId);

				return true;
			}
		}
	}
    TC_write_syslog("\n\t Exit --> checkNetWeightEmpty\n");
	return false;
}

bool checkDesignWeightEmpty(tag_t objTag)
{
    TC_write_syslog("\n\t Inside checkDesignWeightEmpty \n");
    

    char* cDesignWeight = NULL;

    if ((tc_strcmp(cDesignWeight, "") == 0) || (tc_strcmp(cDesignWeight, NULL) == 0))
    {
        int ByPassFlag = 0;
        int n_child = 0;
        tag_t* tValueTags = NULL;

        for (int ii = 0; ii < n_child; ii++)
        {
            char* cPartType = NULL;

            if (tc_strcmp(cPartType, "PLM4_PartRevision") == 0 || tc_strcmp(cPartType, "PLM4_Stand_PartRevision") == 0 || tc_strcmp(cPartType, "PLM4_NP_PartRevision") == 0)
            {
                char* cOnlyDrwg = NULL;

                char* cMMT = NULL;

                if (tc_strcmp(cOnlyDrwg, "Yes") == 0 || tc_strcmp(cMMT, "ZMAT") == 0)
                {// No need to validate Design Weight
                    ByPassFlag = 1;
                }
				if (tc_strcmp(cOnlyDrwg, "No") == 0 && tc_strcmp(cMMT, "ZMAT") != 0)
                {// No need to validate Design Weight
                    bool bWeightControl = false;
                    if (bWeightControl)
                        ByPassFlag = 1;
                }																	
														
            }
        }
        MEM_free(tValueTags);

        if (ByPassFlag == 0)
        {
            char* cDesignId = NULL;
            char* cDesignRevId = NULL;

            TC_write_syslog("\n\t --> Design weight is blank on Design Revision [%s;%s]", cDesignId, cDesignRevId);

          
            return true;
        }

    }

    return false;
}
int checkForUpdatedWeightChecks(tag_t targetObj, char** updatedWeightCheckItems)
{
    int ifail = ITK_ok;
    tag_t cmRelation = NULLTAG;
    tag_t* solnItems = NULL;
    int solnCount = 0;
    int issueCount = 0;
    int totalLen = 1; /* for final null */

    if (updatedWeightCheckItems == NULL)
        return PLM4_invalid_type;

    TC_write_syslog("Entering checkForUpdatedWeightChecks function (two-pass)\n");

    /* Find relation type */
    if (cmRelation == NULLTAG)
        return PLM4_invalid_type;

    /* Get solution items */

    /* ---------------- First Pass: compute required length ---------------- */
    for (int i = 0; i < solnCount; ++i)
    {
        char* objType = NULL;
        char* objString = NULL;
        char* itemId = NULL;
        char* revId = NULL;

        AOM_ask_value_string(solnItems[i], "object_string", &objString);
        AOM_ask_value_string(solnItems[i], "item_id", &itemId);
        AOM_ask_value_string(solnItems[i], "item_revision_id", &revId);

        bool isDesign = (objType &&
            (tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0 ||
                tc_strcmp(objType, "PLM4_Std_DsgnRevision") == 0 ||
                tc_strcmp(objType, "PLM4_Elec_DsgnRevision") == 0));

        bool isPart = (objType &&
            (tc_strcmp(objType, "PLM4_PartRevision") == 0 ||
                tc_strcmp(objType, "PLM4_Stand_PartRevision") == 0 ||
                tc_strcmp(objType, "PLM4_NP_PartRevision") == 0));

        if (isDesign)
        {
            bool designEmpty = false;
            bool calcEmpty = false;
            /* Protect against exceptions inside helpers */
            try { designEmpty = checkDesignWeightEmpty(solnItems[i]); }
            catch (...) { TC_write_syslog("checkForUpdatedWeightChecks: exception in checkDesignWeightEmpty\n"); }
            try { calcEmpty = checkCalculatedWeightEmpty(solnItems[i]); }
            catch (...) { TC_write_syslog("checkForUpdatedWeightChecks: exception in checkCalculatedWeightEmpty\n"); }

            if (designEmpty)
            {
                int lineLen = snprintf(NULL, 0, "  %d. %s - Design Weight empty\n",
                    issueCount + 1,
                    objString ? objString : "Unnamed");
                totalLen += lineLen;
                issueCount++;
            }
            if (calcEmpty)
            {
                int lineLen = snprintf(NULL, 0, "  %d. %s - Calculated Weight empty\n",
                    issueCount + 1,
                    objString ? objString : "Unnamed");
                totalLen += lineLen;
                issueCount++;
            }
        }
        else if (isPart)
        {
            bool netEmpty = false;
            try { netEmpty = checkNetWeightEmpty(solnItems[i]); }
            catch (...) { TC_write_syslog("checkForUpdatedWeightChecks: exception in checkNetWeightEmpty\n"); }

            if (netEmpty)
            {
                int lineLen = snprintf(NULL, 0, "  %d. %s - Net Weight empty\n",
                    issueCount + 1,
                    objString ? objString : "Unnamed");
                totalLen += lineLen;
                issueCount++;
            }
        }

        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
        if (itemId) MEM_free(itemId);
        if (revId) MEM_free(revId);
    }

    if (issueCount == 0)
        totalLen = 1;

    /* Allocate output buffer */
    *updatedWeightCheckItems = (char*)MEM_alloc(totalLen);
    if (*updatedWeightCheckItems == NULL)
    {
        if (solnItems) MEM_free(solnItems);
        return PLM4_file_operation_failed;
    }
    (*updatedWeightCheckItems)[0] = '\0';

    /* ---------------- Second Pass: populate ---------------- */
    if (issueCount > 0)
    {
        int currentCount = 0;
        for (int i = 0; i < solnCount; ++i)
        {
            char* objType = NULL;
            char* objString = NULL;
            char* itemId = NULL;
            char* revId = NULL;

            AOM_ask_value_string(solnItems[i], "object_string", &objString);
            AOM_ask_value_string(solnItems[i], "item_id", &itemId);
            AOM_ask_value_string(solnItems[i], "item_revision_id", &revId);

            bool isDesign = (objType &&
                (tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0 ||
                    tc_strcmp(objType, "PLM4_Std_DsgnRevision") == 0 ||
                    tc_strcmp(objType, "PLM4_Elec_DsgnRevision") == 0));

            bool isPart = (objType &&
                (tc_strcmp(objType, "PLM4_PartRevision") == 0 ||
                    tc_strcmp(objType, "PLM4_Stand_PartRevision") == 0 ||
                    tc_strcmp(objType, "PLM4_NP_PartRevision") == 0));

            if (isDesign)
            {
                bool designEmpty = false;
                bool calcEmpty = false;
                try { designEmpty = checkDesignWeightEmpty(solnItems[i]); }
                catch (...) {}
                try { calcEmpty = checkCalculatedWeightEmpty(solnItems[i]); }
                catch (...) {}

                if (designEmpty)
                {
                    char line[512];
                    snprintf(line, sizeof(line),
                        "  %d. %s - Design Weight empty\n",
                        ++currentCount,
                        objString ? objString : "Unnamed");
                    strcat(*updatedWeightCheckItems, line);
                }
                if (calcEmpty)
                {
                    char line[512];
                    snprintf(line, sizeof(line),
                        "  %d. %s - Calculated Weight empty\n",
                        ++currentCount,
                        objString ? objString : "Unnamed");
                    strcat(*updatedWeightCheckItems, line);
                }
            }
            else if (isPart)
            {
                bool netEmpty = false;
                try { netEmpty = checkNetWeightEmpty(solnItems[i]); }
                catch (...) {}
                if (netEmpty)
                {
                    char line[512];
                    snprintf(line, sizeof(line),
                        "  %d. %s - Net Weight empty\n",
                        ++currentCount,
                        objString ? objString : "Unnamed");
                    strcat(*updatedWeightCheckItems, line);
                }
            }

            if (objType) MEM_free(objType);
            if (objString) MEM_free(objString);
            if (itemId) MEM_free(itemId);
            if (revId) MEM_free(revId);
        }
    }

    if (solnItems) MEM_free(solnItems);

    TC_write_syslog("Exiting checkForUpdatedWeightChecks function (two-pass), issues found: %d\n", issueCount);
    return ITK_ok;
}
/*---------------------------------------------------------------------------
Function     : checkForRevisionDescTranslation
Description  : Two-pass collector (mirrors GetEmptyDescriptionItems) that finds
               PLM4_Mech_DsgnRevision solution items missing localized values
               for plm4_rev_description for each language derived from:
                  - File datasets (GetSetOfFileDataset)
                  - Languages on those datasets (GetLanguageSetFrmDataset)
                  - Preference PLM4_DrawingLanguage_To_Locale_Map (format LANG|locale)
Update       : Uses full AOM_UIF_ask_localized_value_string signature and
               SAFE_SM_FREE for memory cleanup where applicable.
Input        : targetObject
Output       : revDescTranslationItems (allocated buffer; "" if none)
Return       : ITK_ok or error code
---------------------------------------------------------------------------*/
int checkForRevisionDescTranslation(tag_t targetObject, char** revDescTranslationItems)
{
    int ifail = ITK_ok;
    tag_t relType = NULLTAG;
    tag_t* solnItems = NULL;
    int solnCount = 0;
    int issueCount = 0;
    int totalLen = 1; /* null terminator */

    if (revDescTranslationItems == NULL)
        return PLM4_invalid_type;

    TC_write_syslog("Entering checkForRevisionDescTranslation function (two-pass, SAFE_SM_FREE)\n");

    if (relType == NULLTAG)
        return PLM4_invalid_type;


    /* ---------------- First Pass ---------------- */
    for (int i = 0; i < solnCount; ++i)
    {
        char* objType = NULL;

        if (objType && tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0)
        {
            std::vector<tag_t> dsVec;
            if (GetSetOfFileDataset(solnItems[i], dsVec) == ITK_ok && !dsVec.empty())
            {
                std::vector<char*> langVec;
                if (GetLanguageSetFrmDataset(dsVec, langVec) == ITK_ok && !langVec.empty())
                {
                    char** prefVals = NULL;
                    int prefCnt = 0;
                    if (PREF_ask_char_values("PLM4_DrawingLanguage_To_Locale_Map", &prefCnt, &prefVals) == ITK_ok &&
                        prefCnt > 0 && prefVals)
                    {
                        char* objString = NULL;

                        for (size_t l = 0; l < langVec.size(); ++l)
                        {
                            const char* lang = langVec[l];
                            if (!lang || !*lang) continue;

                            const char* locale = NULL;
                            for (int pv = 0; pv < prefCnt && !locale; ++pv)
                            {
                                if (!prefVals[pv]) continue;
                                const char* sep = strchr(prefVals[pv], '|');
                                if (!sep) continue;
                                int langLen = (int)(sep - prefVals[pv]);
                                if (langLen == (int)tc_strlen(lang) &&
                                    strncmp(prefVals[pv], lang, langLen) == 0)
                                {
                                    locale = sep + 1;
                                }
                            }

                            if (locale && *locale)
                            {
                                char* locValue = NULL;
                                char  locStatus = '\0';
                                logical isMaster = FALSE;
                                int rc = AOM_UIF_ask_localized_value_string(
                                    solnItems[i],
                                    "plm4_rev_description",
                                    locale,
                                    &locValue,
                                    &locStatus,
                                    &isMaster);
                                if (rc == ITK_ok)
                                {
                                    if (locValue == NULL || locValue[0] == '\0')
                                    {
                                        int lineLen = snprintf(NULL, 0,
                                            "  %d. %s - Missing translation for language %s (locale %s)\n",
                                            issueCount + 1,
                                            objString ? objString : "Unnamed",
                                            lang,
                                            locale);
                                        totalLen += lineLen;
                                        issueCount++;
                                    }
                                }
                                SAFE_SM_FREE(locValue);
                            }
                        }

                        SAFE_SM_FREE(objString);

                        /* Free preference values */
                        /*for (int pv = 0; pv < prefCnt; ++pv)
                            SAFE_SM_FREE(prefVals[pv]);*/
                        SAFE_SM_FREE(prefVals);
                    }
                }
            }
        }

        SAFE_SM_FREE(objType);
    }

    if (issueCount == 0)
        totalLen = 1;

    *revDescTranslationItems = (char*)MEM_alloc(totalLen);
    if (*revDescTranslationItems == NULL)
    {
        SAFE_SM_FREE(solnItems);
        return PLM4_file_operation_failed;
    }
    (*revDescTranslationItems)[0] = '\0';

    /* ---------------- Second Pass ---------------- */
    if (issueCount > 0)
    {
        int currentCount = 0;

        for (int i = 0; i < solnCount; ++i)
        {
            char* objType = NULL;

            if (objType && tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0)
            {
                std::vector<tag_t> dsVec;
                if (GetSetOfFileDataset(solnItems[i], dsVec) == ITK_ok && !dsVec.empty())
                {
                    std::vector<char*> langVec;
                    if (GetLanguageSetFrmDataset(dsVec, langVec) == ITK_ok && !langVec.empty())
                    {
                        char** prefVals = NULL;
                        int prefCnt = 0;
                        if (PREF_ask_char_values("PLM4_DrawingLanguage_To_Locale_Map", &prefCnt, &prefVals) == ITK_ok &&
                            prefCnt > 0 && prefVals)
                        {
                            char* objString = NULL;

                            for (size_t l = 0; l < langVec.size(); ++l)
                            {
                                const char* lang = langVec[l];
                                if (!lang || !*lang) continue;

                                const char* locale = NULL;
                                for (int pv = 0; pv < prefCnt && !locale; ++pv)
                                {
                                    if (!prefVals[pv]) continue;
                                    const char* sep = tc_strstr(prefVals[pv], "|");
                                    if (!sep) continue;
                                    int langLen = (int)(sep - prefVals[pv]);
                                    if (langLen == (int)tc_strlen(lang) &&
                                        tc_strncasecmp(prefVals[pv], lang, langLen) == 0)
                                    {
                                        locale = sep + 1;
                                    }
                                }

                                if (locale && *locale)
                                {
                                    char* locValue = NULL;
                                    char  locStatus = '\0';
                                    logical isMaster = FALSE;
                                    int rc = AOM_UIF_ask_localized_value_string(
                                        solnItems[i],
                                        "plm4_rev_description",
                                        locale,
                                        &locValue,
                                        &locStatus,
                                        &isMaster);
                                    if (rc == ITK_ok)
                                    {
                                        if (locValue == NULL || locValue[0] == '\0')
                                        {
                                            char line[512];
                                            snprintf(line, sizeof(line),
                                                "  %d. %s - Missing translation for language %s (locale %s)\n",
                                                ++currentCount,
                                                objString ? objString : "Unnamed",
                                                lang,
                                                locale);
                                            strcat(*revDescTranslationItems, line);
                                        }
                                    }
                                    SAFE_SM_FREE(locValue);
                                }
                            }

                            SAFE_SM_FREE(objString);

                            /*for (int pv = 0; pv < prefCnt; ++pv)
                                SAFE_SM_FREE(prefVals[pv]);*/
                            SAFE_SM_FREE(prefVals);
                        }
                    }
                }
            }

            SAFE_SM_FREE(objType);
        }
    }

    SAFE_SM_FREE(solnItems);

    TC_write_syslog("Exiting checkForRevisionDescTranslation function (two-pass), missing translations: %d\n", issueCount);
    return ITK_ok;
}

/*---------------------------------------------------------------------------
Function     : CheckPartsForInitialPPAPValue
Description  : Retrieves information about solution items with empty initial PPAP values
               for part revisions connected to design revisions with parent family
Input        : tag_t targetObj - The target object
               char** emptyPPAPItems - Buffer to store items with empty initial PPAP values
Output       : char* emptyPPAPItems - Filled with formatted items info
Return       : ITK_ok on success else error number
---------------------------------------------------------------------------*/
int CheckPartsForInitialPPAPValue(tag_t targetObj, char** emptyPPAPItems)
{
    int ifail = ITK_ok;
    tag_t cmRelation = NULLTAG;
    tag_t* secObjTags = NULL;
    int secObjCount = 0;
    int emptyPPAPCount = 0;
    int totalLen = 1; // For null terminator

    TC_write_syslog("Entering CheckPartsForInitialPPAPValue function\n");

    // Find the CMHasSolutionItem relation type
    if (cmRelation == NULLTAG)
        return PLM4_invalid_type;

    // Find all secondary objects attached via this relation

    // --- First pass: calculate required buffer size ---
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        char* partFamily = NULL;

        logical isOfType = FALSE;
        tag_t abstDsgnRevTypeTag = NULLTAG;
        tag_t secObjTypeTag = NULLTAG;



        // Check if object is a subtype of PLM4_Abst_DsgnRevision

        if (isOfType == TRUE)
        {

            // Check part family - proceed only if NULL or "Parent"
            if (partFamily != NULL && (tc_strcmp(partFamily, "Parent") == 0 || tc_strcmp(partFamily, "None") == 0))
            {
                // Get connected part revisions via representation_for relation
                tag_t* partTags = NULL;
                int partCount = 0;

                for (int j = 0; j < partCount; j++)
                {
                    char* partObjType = NULL;

                    // Check if part is one of the specified types
                    if (tc_strcmp(partObjType, "PLM4_PartRevision") == 0 ||
                        tc_strcmp(partObjType, "PLM4_Stand_PartRevision") == 0
                        )
                    {
                        char* onlyDrawing = NULL;
                        char* initialPPAP = NULL;


                        // Check if plm4_only_drawing is "No" and plm4_initial_ppap is empty
                        if (onlyDrawing && tc_strcmp(onlyDrawing, "No") == 0 &&
                            (initialPPAP == NULL || initialPPAP[0] == '\0'))
                        {
                            char* partObjString = NULL;

                            int lineLen = snprintf(NULL, 0, "  %d. Design: %s - Part: %s\n",
                                emptyPPAPCount + 1,
                                objString ? objString : "Unnamed",
                                partObjString ? partObjString : "Unnamed Part");
                            totalLen += lineLen;
                            emptyPPAPCount++;

                            if (partObjString) MEM_free(partObjString);
                        }

                        if (onlyDrawing) MEM_free(onlyDrawing);
                        if (initialPPAP) MEM_free(initialPPAP);
                    }

                    if (partObjType) MEM_free(partObjType);
                }

                if (partTags) MEM_free(partTags);
            }

            if (partFamily) MEM_free(partFamily);
        }

        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
    }

    // If no items with empty PPAP, allocate minimal buffer
    if (emptyPPAPCount == 0)
        totalLen = 1;

    // --- Allocate buffer ---
    *emptyPPAPItems = (char*)MEM_alloc(totalLen);
    if (*emptyPPAPItems == NULL)
    {
        if (secObjTags) MEM_free(secObjTags);
        return PLM4_file_operation_failed;
    }
    (*emptyPPAPItems)[0] = '\0';

    // --- Second pass: fill buffer ---
    int currentCount = 0;
    for (int i = 0; i < secObjCount; i++)
    {
        char* objType = NULL;
        char* objString = NULL;
        char* partFamily = NULL;
        logical isOfType = FALSE;
        tag_t abstDsgnRevTypeTag = NULLTAG;
        tag_t secObjTypeTag = NULLTAG;



        // Check if object is a subtype of PLM4_Abst_DsgnRevision

        if (isOfType == TRUE)
        {

            // Check part family - proceed only if NULL or "Parent"
            if (partFamily != NULL && (tc_strcmp(partFamily, "Parent") == 0 || tc_strcmp(partFamily, "None") == 0))
            {
                // Get connected part revisions via representation_for relation
                tag_t* partTags = NULL;
                int partCount = 0;

                for (int j = 0; j < partCount; j++)
                {
                    char* partObjType = NULL;

                    // Check if part is one of the specified types
                    if (tc_strcmp(partObjType, "PLM4_PartRevision") == 0 ||
                        tc_strcmp(partObjType, "PLM4_Stand_PartRevision") == 0
                        )
                    {
                        char* onlyDrawing = NULL;
                        char* initialPPAP = NULL;


                        // Check if plm4_only_drawing is "No" and plm4_initial_ppap is empty
                        if (onlyDrawing && tc_strcmp(onlyDrawing, "No") == 0 &&
                            (initialPPAP == NULL || initialPPAP[0] == '\0'))
                        {
                            char* partObjString = NULL;

                            char line[256];
                            snprintf(line, sizeof(line), "  %d. Design: %s - Part: %s\n",
                                ++currentCount,
                                objString ? objString : "Unnamed",
                                partObjString ? partObjString : "Unnamed Part");
                            strcat(*emptyPPAPItems, line);

                            if (partObjString) MEM_free(partObjString);
                        }

                        if (onlyDrawing) MEM_free(onlyDrawing);
                        if (initialPPAP) MEM_free(initialPPAP);
                    }

                    if (partObjType) MEM_free(partObjType);
                }

                if (partTags) MEM_free(partTags);
            }

            if (partFamily) MEM_free(partFamily);
        }

        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
    }

    if (secObjTags) MEM_free(secObjTags);
    TC_write_syslog("Exiting CheckPartsForInitialPPAPValue function, found %d items with empty initial PPAP values\n", currentCount);
    return ifail;
}
/**
 * Action handler that creates a text dataset with ECO pre-check report content and
 * attaches it to the target object. This handler uses hardcoded values instead of arguments.
 */
int PLM4_AH_ECO_PreCheckReport(EPM_action_message_t msg) {
    int ifail = ITK_ok;
    ResultStatus stat;

    tag_t tRootTask = NULLTAG;
    tag_t tTask = msg.task;

    // Fixed values (no longer using arguments)
    const char* datasetNameBase = "ECO_PreCheck_Report";
    char datasetName[64]; // Buffer to hold concatenated name with timestamp
   
    
    char format[WSO_name_size_c + 1] = "TEXT";

    // Variables for target objects
    int nTargets = 0;
    tag_t* targets = NULL;

    // Dataset creation variables
    tag_t datasetTypeTag = NULLTAG;
    tag_t defaultToolTag = NULLTAG;
    tag_t datasetTag = NULLTAG;
    tag_t fileTag = NULLTAG;

    // Temporary file variables
    char* pszOutFileName = NULL;
    char* pszMergedTextFile = NULL;
    char* timeStamp = NULL;
    char* textContent = NULL;
    char* solutionItemsInfo = NULL;
    char* emptyDescItems = NULL;
    char* revDescTranslationItems = NULL;   /* NEW - Missing localized revision descriptions */
	char* emptyDispositionItems = NULL;
    char* emptyDesignWeightItems = NULL;
    char* updatedWeightCheckItems = NULL;   /* NEW - Missing/empty weight related values */
    char* invalidCheckResultItems = NULL;
    char* emptyMaterialItems = NULL;
    char* emptyNetWeightItems = NULL;
    char* emptySupplyOrderNumItems = NULL;
    char* invalidZukenECOValItems = NULL;
    char* bomValidationItems = NULL;
    char* ktgClassificationItems = NULL;
    char* designAuthorityMismatchItems = NULL;
    char* approverReviewerConflicts = NULL;
    char* bomValidationResults = NULL;
    char* partsInSubVersionWF = NULL;
    char* collectionDrawingIssues = NULL; /* NEW */
    char* outdatedUGPartItems = NULL;      /* NEW (Outdated NX drawings) */
    char* missingRefPartItems = NULL;     /* NEW - Missing Raw/Replace Part PartRevision references */
    char* checkedOutItems = NULL;
    char* emptyPPAPItems = NULL;         /* NEW - Empty Initial PPAP Values */
    char* emptyDesignDeptItems = NULL;
    FILE* tempFile = NULL;
    tag_t dsTag = NULLTAG;
    tag_t relTypeTag = NULLTAG;
    tag_t tRelation = NULLTAG;
    tag_t cmRelation = NULLTAG;
    tag_t* secObjTags = NULL;
    int secObjCount = 0;
    TC_write_syslog("*** Entering PLM4_AH_ECO_PreCheckReport ***\n");

    try {
        // Get root task

        // Get target objects

        if (nTargets == 0) {
            TC_write_syslog("ERROR: No target objects found\n");
            EMH_store_error_s1(EMH_severity_error, PLM4_no_target_found, "No target objects");
            throw IFail(PLM4_no_target_found);
        }
        if (nTargets > 1) {
            TC_write_syslog("ERROR: Multiple target objects found\n");
            EMH_store_error_s1(EMH_severity_error, PLM4_multi_target_found, "Multiple target objects");
            throw IFail(PLM4_multi_target_found);
        }

        char* targetObjType = NULL;
        if (tc_strcmp(targetObjType, "PLM4_gECORevision") != 0) {
            TC_write_syslog("ERROR: Target object is not of type PLM4_gECORevision\n");
            if (targetObjType) MEM_free(targetObjType);
            EMH_store_error_s1(EMH_severity_error, PLM4_invalid_type, "Target is not PLM4_gECORevision");
            throw IFail(PLM4_invalid_type);
        }
        if (targetObjType) MEM_free(targetObjType);
        
        // Generate timestamp for the report
        ifail = GetCurrentDateTimeStamp(&timeStamp);
        if (ifail != ITK_ok) {
            TC_write_syslog("ERROR: Failed to generate timestamp\n");
            throw IFail(ifail);
        }
         //Get EC item_id
        char* cECId = NULL;
        // Create timestamp for dataset name (simpler format)
        time_t now = time(NULL);
        struct tm* tm_now = localtime(&now);
        char nameTimestamp[22];
        strftime(nameTimestamp, sizeof(nameTimestamp), "%Y%m%d%H%M%S", tm_now);
        
        // Concatenate dataset name with timestamp
        sprintf(datasetName, "%s_%s", datasetNameBase, nameTimestamp);
        TC_write_syslog("Dataset name with timestamp: %s\n", datasetName);

       
        // Get items with empty descriptions
        ifail = GetEmptyDescriptionItems(targets[0], &emptyDescItems);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to get empty description items\n");
            // Continue anyway, just won't have the empty description items section
            emptyDescItems = (char*)MEM_alloc(2 * sizeof(char));
            strcpy(emptyDescItems, "");
        }
        ifail = checkForRevisionDescTranslation(targets[0], &revDescTranslationItems);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to collect revision description translation issues\n");
            revDescTranslationItems = (char*)MEM_alloc(2);
            if (revDescTranslationItems) tc_strcpy(revDescTranslationItems, "");
        }
        // Get items with empty Disposition
        ifail = GetEmptyDispositionItems(targets[0], &emptyDispositionItems);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to get empty disposition items\n");
            // Continue anyway, just won't have the empty description items section
            emptyDispositionItems = (char*)MEM_alloc(2 * sizeof(char));
            strcpy(emptyDispositionItems, "");
        }
        // Get items with empty design department for ITS items

        ifail = GetEmptyDesignDeptItems(targets[0], &emptyDesignDeptItems);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to get empty design department items\n");
            // Continue anyway, just won't have this section
            emptyDesignDeptItems = (char*)MEM_alloc(2 * sizeof(char));
            strcpy(emptyDesignDeptItems, "");
        }
        // Get items with empty material values
       
        ifail = GetEmptyMaterialItems(targets[0], &emptyMaterialItems);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to get empty material items\n");
            // Continue anyway, just won't have the empty material items section
            emptyMaterialItems = (char*)MEM_alloc(2 * sizeof(char));
            strcpy(emptyMaterialItems, "");
        }

		// Get items with invalid check results
       
        ifail = GetCheckResultItems(targets[0], &invalidCheckResultItems);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to get invalid check result items\n");
            // Continue anyway, just won't have the invalid check result items section
            invalidCheckResultItems = (char*)MEM_alloc(2 * sizeof(char));
            strcpy(invalidCheckResultItems, "");
        }

        // Get items with empty design weight values
        char* emptyDesignWeightItems = NULL;
        //ifail = GetEmptyDesignWeightItems(targets[0], &emptyDesignWeightItems);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to get empty design weight items\n");
            // Continue anyway, just won't have the empty design weight items section
            emptyDesignWeightItems = (char*)MEM_alloc(2 * sizeof(char));
            strcpy(emptyDesignWeightItems, "");
        }
        // Updated weight checks (design/calculated/net) - two-pass collector
        ifail = checkForUpdatedWeightChecks(targets[0], &updatedWeightCheckItems);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to run updated weight checks\n");
            updatedWeightCheckItems = (char*)MEM_alloc(2);
            if (updatedWeightCheckItems) strcpy(updatedWeightCheckItems, "");
        }

        // Get items with empty supply order information
        
        ifail = GetEmptySupplyOrderNumItems(targets[0], &emptySupplyOrderNumItems);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to get empty supply order items\n");
            // Continue anyway, just won't have the empty supply order items section
            emptySupplyOrderNumItems = (char*)MEM_alloc(2 * sizeof(char));
            strcpy(emptySupplyOrderNumItems, "");
        }
        /* Missing referenced Raw / Replace Part Numbers */
        ifail = checkForReplacePartNumOrRawPartNumExist(targets[0], &missingRefPartItems);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to check raw/replace part number references\n");
            missingRefPartItems = (char*)MEM_alloc(2);
            if (missingRefPartItems) strcpy(missingRefPartItems, "");
        }
        // Get items with invalid Zuken ECO values
        
        ifail = GetInvalidZukenECOValItems(targets[0], &invalidZukenECOValItems);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to get invalid Zuken ECO value items\n");
            // Continue anyway, just won't have the invalid Zuken ECO value items section
            invalidZukenECOValItems = (char*)MEM_alloc(2 * sizeof(char));
            strcpy(invalidZukenECOValItems, "");
        }

        // Get checked out items
       
        ifail = GetCheckedOutItems(targets[0], &checkedOutItems);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to get checked-out items\n");
            // Continue anyway, just won't have the checked-out items section
            checkedOutItems = (char*)MEM_alloc(2 * sizeof(char));
            strcpy(checkedOutItems, "");
        }

        // Call the new CheckBOMValidations function
       
        ifail = CheckBOMValidations(targets[0], &bomValidationResults);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to perform BOM validations\n");
            // Continue anyway, just won't have the BOM validation results section
            bomValidationResults = (char*)MEM_alloc(2 * sizeof(char));
            strcpy(bomValidationResults, "");
        }

       
        // Get design authority mismatched items
       
        ifail = GetDesignAuthorityMismatchedItems(targets[0], &designAuthorityMismatchItems);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to get design authority mismatched items\n");
            // Continue anyway, just won't have the design authority mismatch section
            designAuthorityMismatchItems = (char*)MEM_alloc(2 * sizeof(char));
            strcpy(designAuthorityMismatchItems, "");
        }
        
        // Check for KTG classification
        
        ifail = CheckItemsKTGClassified(targets[0], &ktgClassificationItems);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to check KTG classification items\n");
            // Continue anyway, just won't have the KTG classification section
            ktgClassificationItems = (char*)MEM_alloc(2 * sizeof(char));
            strcpy(ktgClassificationItems, "");
        }

        
        ifail = CheckPartsInSubVersionWF(targets[0], &partsInSubVersionWF);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to check parts in Subversion workflow\n");
            partsInSubVersionWF = (char*)MEM_alloc(2 * sizeof(char));
            strcpy(partsInSubVersionWF, "");
        }
        /* NEW: Collection Drawing Issues */
        collectionDrawingIssues = (char*)MEM_alloc(2);
        strcpy(collectionDrawingIssues, "");
        ifail = GetCollectionDrawingIssues(targets[0], &collectionDrawingIssues);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to get collection drawing issues\n");
            collectionDrawingIssues = (char*)MEM_alloc(2);
            strcpy(collectionDrawingIssues, "");
        }
        /* NEW: Outdated NX Drawing Items */
        outdatedUGPartItems = (char*)MEM_alloc(2);
        strcpy(outdatedUGPartItems, "");
        ifail = GetOutdatedUGPartItems(targets[0], &outdatedUGPartItems);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to get outdated NX drawing items\n");
            outdatedUGPartItems = (char*)MEM_alloc(2);
            strcpy(outdatedUGPartItems, "");
        }

        /* NEW: Check for empty initial PPAP values */
        ifail = CheckPartsForInitialPPAPValue(targets[0], &emptyPPAPItems);
        if (ifail != ITK_ok) {
            TC_write_syslog("WARNING: Failed to check for empty initial PPAP values\n");
            emptyPPAPItems = (char*)MEM_alloc(2);
            strcpy(emptyPPAPItems, "");
        }

        int textContentSize = tc_strlen(partsInSubVersionWF) +
            tc_strlen(ktgClassificationItems) +
            tc_strlen(designAuthorityMismatchItems) +
            tc_strlen(bomValidationResults) +
            tc_strlen(checkedOutItems) +
            tc_strlen(invalidZukenECOValItems) +
            tc_strlen(emptyMaterialItems) +
            tc_strlen(emptySupplyOrderNumItems) +
            tc_strlen(emptyDesignWeightItems) +
            tc_strlen(updatedWeightCheckItems) +      /* NEW */
            tc_strlen(invalidCheckResultItems) +
            tc_strlen(emptyDispositionItems) +
            tc_strlen(emptyDesignDeptItems) +
            tc_strlen(emptyDescItems) +
            tc_strlen(missingRefPartItems) +
            tc_strlen(revDescTranslationItems) +
            tc_strlen(emptyPPAPItems) +
            tc_strlen(collectionDrawingIssues) + tc_strlen(outdatedUGPartItems); /* NEW size inclusion */

        // Generate the pre-check report content as HTML
        textContent = (char*)MEM_alloc(((size_t)textContentSize + 32768) * sizeof(char)); // Ensure safe arithmetic
        if (textContent == NULL) {
            TC_write_syslog("ERROR: Memory allocation failed for report content\n");
            throw IFail(PLM4_file_operation_failed);
        }
        

        // HTML report header and structure
        sprintf(textContent,
            "<!DOCTYPE html>\n"
            "<html lang=\"en\">\n"
            "<head>\n"
            "  <meta charset=\"UTF-8\">\n"
            "  <title>ECO Pre-Check Report</title>\n"
            "  <style>\n"
            "    body { font-family: Arial, sans-serif; margin: 20px; }\n"
            "    h1 { color: #2E5C99; }\n"
            "    h2 { color: #3A3A3A; border-bottom: 1px solid #CCC; padding-bottom: 2px; }\n"
            "    pre { background: #F8F8F8; border: 1px solid #EEE; padding: 10px; overflow-x: auto; }\n"
            "    .section { margin-bottom: 24px; }\n"
            "  </style>\n"
            "</head>\n"
            "<body>\n"
            "<h1>ECO Pre-Check Report</h1>\n"
            "<div><b>Generated:</b> %s</div>\n"
			"<div><b>EC Number:</b> %s</div>\n"																		   
            "<h2>Summary of checks</h2>\n"

            "<div class=\"section\"><h3>Revision Description To Fill:</h3><pre>%s</pre></div>\n"
            "<div class=\"section\"><h3>Missing Localized Revision Descriptions:</h3><pre>%s</pre></div>\n"  /* NEW */
            "<div class=\"section\"><h3>Disposition To Fill:</h3><pre>%s</pre></div>\n"
            "<div class=\"section\"><h3>ITS Items Missing Design Department:</h3><pre>%s</pre></div>\n"
            "<div class=\"section\"><h3>Basic Material To Fill:</h3><pre>%s</pre></div>\n"
            "<div class=\"section\"><h3>Design Quality Check Value:</h3><pre>%s</pre></div>\n"
            /*"<div class=\"section\"><h3>Design Weight To Fill:</h3><pre>%s</pre></div>\n"*/
            "<div class=\"section\"><h3>Design/Calculated Weights To Fill:</h3><pre>%s</pre></div>\n"  /* NEW */
            "<div class=\"section\"><h3>Supply and Order Info To Fill:</h3><pre>%s</pre></div>\n"
            "<div class=\"section\"><h3>Missing Referenced Raw/Replace Part Numbers:</h3><pre>%s</pre></div>\n"
            "<div class=\"section\"><h3>Initial PPAP Value Missing:</h3><pre>%s</pre></div>\n"
            "<div class=\"section\"><h3>Invalid Zuken ECO Values:</h3><pre>%s</pre></div>\n"
            "<div class=\"section\"><h3>Checked Out Items:</h3><pre>%s</pre></div>\n"
            "<div class=\"section\"><h3>BOM Validation Results:</h3><pre>%s</pre></div>\n"
            "<div class=\"section\"><h3>Design Authority Mismatches:</h3><pre>%s</pre></div>\n"
            "<div class=\"section\"><h3>KTG Classification Missing:</h3><pre>%s</pre></div>\n"
            "<div class=\"section\"><h3>Parts In Subversion workflow:</h3><pre>%s</pre></div>\n"
            "<div class=\"section\"><h3>Collection Drawing Issues:</h3><pre>%s</pre></div>\n"
            "<div class=\"section\"><h3>Outdated NX Drawings (UGPART vs UGMASTER):</h3><pre>%s</pre></div>\n"/* NEW SECTION */
            "<div style=\"margin-top:32px; color:#888;\">Report generated automatically by PLM4_AH_ECO_PreCheckReport</div>\n"
            "</body>\n"
            "</html>\n",
            timeStamp,
			cECId,																		  
            tc_strlen(emptyDescItems)>0 ? emptyDescItems : "None",
            tc_strlen(revDescTranslationItems) > 0 ? revDescTranslationItems : "None",  /* NEW */
            tc_strlen(emptyDispositionItems) > 0 ? emptyDispositionItems : "None",
            tc_strlen(emptyDesignDeptItems) > 0 ? emptyDesignDeptItems : "None",
            tc_strlen(emptyMaterialItems) > 0 ? emptyMaterialItems : "None",
            tc_strlen(invalidCheckResultItems) > 0 ? invalidCheckResultItems : "None",
            /*tc_strlen(emptyDesignWeightItems) > 0 ? emptyDesignWeightItems : "None",*/
            tc_strlen(updatedWeightCheckItems) > 0 ? updatedWeightCheckItems : "None",  /* NEW */
            tc_strlen(emptySupplyOrderNumItems) > 0 ? emptySupplyOrderNumItems : "None",
            tc_strlen(missingRefPartItems) > 0 ? missingRefPartItems : "None",
            tc_strlen(emptyPPAPItems) > 0 ? emptyPPAPItems : "None",
            tc_strlen(invalidZukenECOValItems)>0 ? invalidZukenECOValItems : "None",
            tc_strlen(checkedOutItems) > 0 ? checkedOutItems : "None",
            tc_strlen(bomValidationResults) > 0 ? bomValidationResults : "None",
            tc_strlen(designAuthorityMismatchItems) > 0 ? designAuthorityMismatchItems : "None",
            tc_strlen(ktgClassificationItems) > 0 ? ktgClassificationItems : "None",
            tc_strlen(partsInSubVersionWF) > 0 ? partsInSubVersionWF : "None",
            tc_strlen(collectionDrawingIssues) > 0 ? collectionDrawingIssues : "None",
            tc_strlen(outdatedUGPartItems) > 0 ? outdatedUGPartItems : "None" /* NEW ARG */
        );

        // Create a temporary file with the HTML content
        pszOutFileName = tempnam(NULL, "plm4_ec_chk_rep");
        if (pszOutFileName == NULL) {
            TC_write_syslog("ERROR: Failed to create temporary filename\n");
            throw IFail(PLM4_file_operation_failed);
        }
        
        // Properly allocate and format the temporary file name
        pszMergedTextFile = (char*)MEM_alloc((strlen(pszOutFileName) + 6) * sizeof(char)); // +6 for ".html" and null terminator
        if (pszMergedTextFile == NULL) {
            TC_write_syslog("ERROR: Memory allocation failed for file path\n");
            throw IFail(PLM4_file_operation_failed);
        }
        sprintf(pszMergedTextFile, "%s.html", pszOutFileName);

        // Write HTML content to temporary file
        tempFile = fopen(pszMergedTextFile, "w");
        if (tempFile == NULL) {
            TC_write_syslog("ERROR: Failed to create temporary file\n");
            throw IFail(PLM4_file_operation_failed);
        }

        fprintf(tempFile, "%s", textContent);
        fclose(tempFile);
        tempFile = NULL;
        
        // Create the dataset with timestamped name
        ifail = createTextDataset(pszMergedTextFile, datasetName, &dsTag);
        if (ifail != ITK_ok || dsTag == NULLTAG) {
            TC_write_syslog("ERROR: Failed to create text dataset\n");
            throw IFail(ifail != ITK_ok ? ifail : PLM4_invalid_type);
        }
        
        // Attach dataset to target object
       
      

    }
    catch (IFail& ex) {
        ifail = ex.ifail();
        TC_write_syslog("ERROR: Exception in PLM4_AH_ECO_PreCheckReport: %d\n", ifail);
    }

    // Clean up resources
    if (tempFile) fclose(tempFile);
    if (pszMergedTextFile) {
        unlink(pszMergedTextFile);
        MEM_free(pszMergedTextFile);
    }
    if (pszOutFileName) free(pszOutFileName); // tempnam uses malloc
    if (timeStamp) MEM_free(timeStamp);
    if (textContent) MEM_free(textContent);
    if (solutionItemsInfo) MEM_free(solutionItemsInfo);
    if (emptyDescItems) MEM_free(emptyDescItems);
    if (invalidCheckResultItems) MEM_free(invalidCheckResultItems);
    if (secObjTags) MEM_free(secObjTags);
    if (emptyMaterialItems) MEM_free(emptyMaterialItems);
    
    if (emptyDesignWeightItems) MEM_free(emptyDesignWeightItems);
    if (emptyNetWeightItems) MEM_free(emptyNetWeightItems);
    if (emptySupplyOrderNumItems) MEM_free(emptySupplyOrderNumItems);
    if (invalidZukenECOValItems) MEM_free(invalidZukenECOValItems);
    if (designAuthorityMismatchItems) MEM_free(designAuthorityMismatchItems);
    if (approverReviewerConflicts) MEM_free(approverReviewerConflicts);
    if (ktgClassificationItems) MEM_free(ktgClassificationItems);
    if (partsInSubVersionWF) MEM_free(partsInSubVersionWF);
    if (collectionDrawingIssues) MEM_free(collectionDrawingIssues); /* NEW FREE */
    if (outdatedUGPartItems) MEM_free(outdatedUGPartItems);
    if (missingRefPartItems) MEM_free(missingRefPartItems);
    if (updatedWeightCheckItems) MEM_free(updatedWeightCheckItems); /* NEW */
    if (revDescTranslationItems) MEM_free(revDescTranslationItems);  /* NEW */
    if (emptyDesignDeptItems) MEM_free(emptyDesignDeptItems);
    if (emptyPPAPItems) MEM_free(emptyPPAPItems); /* NEW FREE for PPAP items */
    // Clean up resources:
    if (checkedOutItems) MEM_free(checkedOutItems);
    if (bomValidationResults) MEM_free(bomValidationResults); // Add this line
    


    // Ensure the variable is properly initialized and used in the existing code

    if (targets) MEM_free(targets);

    TC_write_syslog("*** Leaving PLM4_AH_ECO_PreCheckReport with status %d ***\n", ifail);
    return ifail;
}

/*---------------------------------------------------------------------------
Function     : createTextDataset
Description  : Creates a text dataset with the input file name
Input        : char *txt_file_name  Text file name to attach as named reference
               char *dataset_name   Name of the dataset
Output       : tag_t *dataset_tag    Tag of the created dataset
Return       : ITK_ok on success else error number
---------------------------------------------------------------------------*/
int createTextDataset(char* txt_file_name,  /* <I> */
    char* dataset_name,   /*<I> */
    tag_t* dataset_tag   /*<O> */)
{
    int iRetCode = ITK_ok;

    tag_t file_tag = NULLTAG;
    IMF_file_t file_desc;
    tag_t new_ds_tag = NULLTAG;

    TC_write_syslog("%s \n", "Entering createTextDataset");

    // Input validation
    if (txt_file_name == NULL || dataset_name == NULL || dataset_tag == NULL) {
        TC_write_syslog("%s \n", "Invalid Inputs");
        return PLM4_invalid_type;
    }

    TC_write_syslog("txt_file_name is <%s> \n", txt_file_name);
    TC_write_syslog("dataset_name is <%s> \n", dataset_name);

    // Truncate dataset name if longer than 32 characters
    if (strlen(dataset_name) > 32) {
        dataset_name[32] = '\0';
    }

    /* This are the steps in creating a new dataset of type TEXT
    1.) Create a dataset with a TEXT type.
    2.) Import the text file that we have into IMAN using the IMF functions.
    3.) Save that imported file.
    4.) Add this new file as a named reference to the created dataset.
    5.) Set the TextEditor tool to the dataset.
    6.) Set the format of the dataset to ascii.
    7.) Save the newly created dataset.
    */

    // Find dataset type
    int stat;
    tag_t datasettype_tag = NULLTAG;
    char dst_type[AE_datasettype_name_size_c + 1];
    //strcpy(dst_type, "Text");
    strcpy(dst_type, "HTML");
    
    stat = AE_find_datasettype2(dst_type, &datasettype_tag);
    if (stat != ITK_ok) {
        TC_printf("Error %d finding datasettype %s.\n", stat, dst_type);
        return stat;
    }
    else if (datasettype_tag == NULLTAG) {
        TC_printf("DatasetType %s does not exist.\n", dst_type);
        return PLM4_invalid_type;
    }

    // Create dataset
    
    TC_write_syslog("new_ds_tag is <%d> \n", new_ds_tag);
    
    // Find the TextEditor tool
    tag_t tool_tag = NULLTAG;
    char tool_name[WSO_name_size_c + 1];
    //strcpy(tool_name, "TextEditor");
    strcpy(tool_name, "IExplore");

    stat = AE_find_tool2(tool_name, &tool_tag);
    if (stat != ITK_ok) {
        TC_printf("Error %d finding tool %s.\n", stat, tool_name);
        return stat;
    }
    else if (tool_tag == NULLTAG) {
        TC_printf("Tool %s does not exist.\n", tool_name);
        return PLM4_no_default_tool;
    }

    // Import the file

    // Add named reference
    char my_local_copy_refname[AE_reference_size_c + 1];
    AE_reference_type_t my_ref_type = AE_ASSOCIATION;
   
    //strcpy(my_local_copy_refname, "Text");
    strcpy(my_local_copy_refname, "HTML");
    stat = AE_add_dataset_named_ref2(new_ds_tag, my_local_copy_refname, my_ref_type, file_tag);
    if (stat != ITK_ok) {
        TC_printf("Error %d adding dataset named reference.\n", stat);
        return stat;
    }

    // Set tool and format
    TC_write_syslog("tool_tag is <%d> \n", tool_tag);
    
    // Delete the temporary text file
    unlink(txt_file_name);

    // Return the dataset tag
    *dataset_tag = new_ds_tag;

    TC_write_syslog("%s \n", "Leaving createTextDataset");
    return iRetCode;
}

/*---------------------------------------------------------------------------
Function     : CheckBOMValidations
Description  : Validates BOM structure for solution items according to specific rules
Input        : tag_t targetObj - The target object
               char** bomValidationResults - Buffer to store BOM validation results
Output       : char* bomValidationResults - Filled with formatted validation info
Return       : ITK_ok on success else error number
---------------------------------------------------------------------------*/
int CheckBOMValidations(tag_t targetObj, char** bomValidationResults)
{
    int ifail = ITK_ok;
    tag_t cmRelation = NULLTAG;
    tag_t* secObjTags = NULL;
    int secObjCount = 0;
    int validationIssueCount = 0;
    int totalLen = 1; // For null terminator

    TC_write_syslog("Entering CheckBOMValidations function (two-pass)\n");

    // Get ECO ID
    char* ecoID = NULL;

    // Find the CMHasSolutionItem relation type
    if (cmRelation == NULLTAG) {
        if (ecoID) MEM_free(ecoID);
        return PLM4_invalid_type;
    }

    // Find all secondary objects attached via this relation

    // --- First pass: calculate required buffer size ---
    for (int i = 0; i < secObjCount; i++) {
        char* objType = NULL;
        char* objString = NULL;


        if (tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Elec_DsgnRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Elec_ProjRevision") == 0)
        {
            int bvrCount = 0;
            tag_t* bvrTags = NULL;

            for (int j = 0; j < bvrCount; j++) {
                tag_t window = NULLTAG;
                tag_t top_bom_line = NULLTAG;
                int childCount = 0;
                tag_t* childTags = NULL;

                for (int k = 0; k < childCount; k++) {
                    tag_t childObjTag = childTags[k];
                    if (childObjTag == NULLTAG) continue;

                    char* childObjString = NULL;
                    char* bomChildStatusName = NULL;
                    char* activeChange = NULL;
                    char* childObjType = NULL;
					char* cpInProcessValue = NULL;  

                    bool hasIssue = false;
                    char issueDesc[512] = "";
                    bool skipCheck = false;

                    if (bomChildStatusName == NULL || bomChildStatusName[0] == '\0') {
                        if (preCheckIfPrevRevIsInValidStatus(childObjTag, prod_status_relName) == true) {
                            skipCheck = true;
                        }
                        if (!skipCheck) {
                            if (activeChange == NULL || activeChange[0] == '\0') {
                                sprintf(issueDesc, "No release status and not attached to an eco");
                                hasIssue = true;
                            }
                            else if (ecoID && tc_strcmp(ecoID, activeChange) != 0) {
                                sprintf(issueDesc, "Attached to different ECO: %s", activeChange);
                                hasIssue = true;
                            }
                        }
                    }
                    else {
                        if (precheckDesignHasRequiredStatusIfAuxGeomYes(childObjTag, bomChildStatusName, mech_dsgn_object_type, dsgnRel_status)) {
                            skipCheck = true;
                        }
                        if (tc_strcmp(bomChildStatusName, "Pending") == 0 && (ecoID && tc_strcasecmp(ecoID, activeChange) != 0)) {
							skipCheck = true;
                        }

                        if (!skipCheck) {
                            if (tc_strcmp(bomChildStatusName, "PLM4_Production_Release") != 0 && tc_strcmp(bomChildStatusName, "Production Release") != 0) {

                                sprintf(issueDesc, "Not a Production Release");
                                hasIssue = true;
                            }
							else if ((tc_strcmp(bomChildStatusName, PROD_RELEASE) == 0 || tc_strcmp(bomChildStatusName, PROD_RELEASE_REALNAME) == 0) && tc_strcmp(cpInProcessValue, "True") == 0)																																	
                            {
                                sprintf(issueDesc, "Production Release that is still In-Process");
                                hasIssue = true;	 
								 
                            }
                        }
                    }

                    if (hasIssue) {
                        int lineLen = snprintf(NULL, 0, "  %d. Assembly: %s - Child: %s - Issue: %s\n",
                            validationIssueCount + 1,
                            objString ? objString : "Unknown",
                            childObjString ? childObjString : "Unknown",
                            issueDesc);
                        totalLen += lineLen;
                        validationIssueCount++;
                    }

                    if (childObjString) MEM_free(childObjString);
                    if (bomChildStatusName) MEM_free(bomChildStatusName);
                    if (activeChange) MEM_free(activeChange);
                    if (childObjType) MEM_free(childObjType);
                }
                if (childTags) MEM_free(childTags);
            }
            if (bvrTags) MEM_free(bvrTags);
        }
        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
    }

    if (validationIssueCount == 0)
        totalLen = 1;

    // --- Allocate buffer ---
    *bomValidationResults = (char*)MEM_alloc(totalLen);
    if (*bomValidationResults == NULL) {
        if (secObjTags) MEM_free(secObjTags);
        if (ecoID) MEM_free(ecoID);
        return PLM4_file_operation_failed;
    }
    (*bomValidationResults)[0] = '\0';

    // --- Second pass: fill buffer ---
    int currentCount = 0;
    for (int i = 0; i < secObjCount; i++) {
        char* objType = NULL;
        char* objString = NULL;


        if (tc_strcmp(objType, "PLM4_Mech_DsgnRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Elec_DsgnRevision") == 0 ||
            tc_strcmp(objType, "PLM4_Elec_ProjRevision") == 0)
        {
            int bvrCount = 0;
            tag_t* bvrTags = NULL;

            for (int j = 0; j < bvrCount; j++) {
                tag_t window = NULLTAG;
                tag_t top_bom_line = NULLTAG;
                int childCount = 0;
                tag_t* childTags = NULL;

                for (int k = 0; k < childCount; k++) {
                    tag_t childObjTag = childTags[k];
                    if (childObjTag == NULLTAG) continue;

                    char* childObjString = NULL;
                    char* bomChildStatusName = NULL;
                    char* activeChange = NULL;
                    char* childObjType = NULL;
					char* cpInProcessValue = NULL;							  
													

                    bool hasIssue = false;
                    char issueDesc[512] = "";
                    bool skipCheck = false;

                    if (bomChildStatusName == NULL || bomChildStatusName[0] == '\0') {
                        if (preCheckIfPrevRevIsInValidStatus(childObjTag, prod_status_relName) == true) {
                            skipCheck = true;
                        }
                        if (!skipCheck) {
                            if (activeChange == NULL || activeChange[0] == '\0') {
                                sprintf(issueDesc, "No release status and not attached to an eco");
                                hasIssue = true;
                            }
                            else if (ecoID && tc_strcmp(ecoID, activeChange) != 0) {
                                sprintf(issueDesc, "Attached to different ECO: %s", activeChange);
                                hasIssue = true;
                            }
                        }
                    }
                    else {
                        if (precheckDesignHasRequiredStatusIfAuxGeomYes(childObjTag, bomChildStatusName, mech_dsgn_object_type, dsgnRel_status)) {
                            skipCheck = true;
                        }
                        if (tc_strcmp(bomChildStatusName, "Pending") == 0 && (ecoID && tc_strcasecmp(ecoID, activeChange) != 0)) {
                            skipCheck = true;
                        }
                        if (!skipCheck) {

                            if (tc_strcmp(bomChildStatusName, "PLM4_Production_Release") != 0 && tc_strcmp(bomChildStatusName, "Production Release") != 0) {

                                sprintf(issueDesc, "Not a Production Release");
                                hasIssue = true;
                            }
							else if ((tc_strcmp(bomChildStatusName, PROD_RELEASE) == 0 || tc_strcmp(bomChildStatusName, PROD_RELEASE_REALNAME) == 0) && tc_strcmp(cpInProcessValue, "True") == 0)																	  
                            {														
                                sprintf(issueDesc, "Production Release that is still In-Process");																	   
                                hasIssue = true;
                            }    
                        }
                    }

                    if (hasIssue) {
                        char line[1024];
                        snprintf(line, sizeof(line), "  %d. Assembly: %s - Child: %s - Issue: %s\n",
                            ++currentCount,
                            objString ? objString : "Unknown",
                            childObjString ? childObjString : "Unknown",
                            issueDesc);
                        strcat(*bomValidationResults, line);
                    }

                    if (childObjString) MEM_free(childObjString);
                    if (bomChildStatusName) MEM_free(bomChildStatusName);
                    if (activeChange) MEM_free(activeChange);
                    if (childObjType) MEM_free(childObjType);
                }
                if (childTags) MEM_free(childTags);
            }
            if (bvrTags) MEM_free(bvrTags);
        }
        if (objType) MEM_free(objType);
        if (objString) MEM_free(objString);
    }

    if (secObjTags) MEM_free(secObjTags);
    if (ecoID) MEM_free(ecoID);

    TC_write_syslog("Exiting CheckBOMValidations function (two-pass), found %d BOM validation issues\n", currentCount);
    return ifail;
}


/*Function to check if specified Design is having required status when auxiliary geometry set to Yes*/
bool precheckDesignHasRequiredStatusIfAuxGeomYes(tag_t bomChildTag, char* bomChildStatusName, const char* reqObjectType, const char* reqStatus) {
    char* objectType = NULL;

    const char* objType = NULL;

    if (tc_strcasecmp(objectType, "PLM4_Elec_DsgnRevision") == 0) {
        objType = "PLM4_Elec_Dsgn";
    }
    if (tc_strcasecmp(objectType, "PLM4_Mech_DsgnRevision") == 0) {
        objType = "PLM4_Mech_Dsgn";
    }
    if (tc_strcasecmp(objectType, "PLM4_Std_DsgnRevision") == 0) {
        objType = "PLM4_Std_Dsgn";
    }
    if (tc_strcasecmp(objectType, "PLM4_Elec_ProjRevision") == 0) {
        objType = "PLM4_Elec_Proj";
    }

    if (tc_strcasecmp(objectType, reqObjectType) == 0) {
        char* cpItemID = NULL;

        int iSearchItems = 0;
        tag_t* tpSearchItemsTags = NULL;
        const char* cpSearchNames[2] = { "item_id","object_type" };
        const char* cpSearchValues[2] = { cpItemID,objType };


        char* bomChildAuxGeomValue = NULL;


        if ((tc_strcmp(bomChildAuxGeomValue, "Yes") == 0) && (tc_strcmp(bomChildStatusName, reqStatus) == 0)) {
            return true;
        }
        else {
            return false;
        }
        SAFE_SM_FREE(bomChildAuxGeomValue);
    }
    SAFE_SM_FREE(objectType);
    return false;
}


/*---------------------------------------------------------------------------
Function     : GetCollectionDrawingIssues
Description  : Collects issues related to Collection Drawing relationships for
               all ECO solution items (via CMHasSolutionItem).
               Rules:
                 1) For each solution item (design) that is PRIMARY in
                    plm4_documented_by (has secondary CDs):
                       - Every secondary (CD) must also be present in the ECO
                         solution item set. Missing ones are reported.
                 2) For each solution item that is SECONDARY in plm4_documented_by
                    (it is itself a collection drawing documented by a design):
                       - It must be the latest revision. If not, it is reported.
               Output is a dynamically allocated buffer (two-pass pattern)
               similar to GetEmptyDescriptionItems.
Input        : tag_t targetObj
               char** collectionDrawingIssues (allocated & filled on success)
Output       : *collectionDrawingIssues points to newline separated issue lines
Return       : ITK_ok or specific error code (PLM4_invalid_type / PLM4_file_operation_failed)
---------------------------------------------------------------------------*/
static logical _isLatestRevision(tag_t revTag)
{
    if (revTag == NULLTAG) return FALSE;
    tag_t itemTag = NULLTAG;
    tag_t latestRev = NULLTAG;
    char* thisRevId = NULL;
    char* latestRevId = NULL;
    logical isLatest = FALSE;

    if (ITEM_ask_item_of_rev(revTag, &itemTag) != ITK_ok) return FALSE;
    if (ITEM_ask_latest_rev(itemTag, &latestRev) != ITK_ok) return FALSE;
    if (ITEM_ask_rev_id2(revTag, &thisRevId) != ITK_ok) return FALSE;
    if (ITEM_ask_rev_id2(latestRev, &latestRevId) != ITK_ok)
    {
        if (thisRevId) MEM_free(thisRevId);
        return FALSE;
    }

    if (thisRevId && latestRevId && tc_strcasecmp(thisRevId, latestRevId) == 0)
        isLatest = TRUE;

    if (thisRevId) MEM_free(thisRevId);
    if (latestRevId) MEM_free(latestRevId);
    return isLatest;
}

int GetCollectionDrawingIssues(tag_t targetObj, char** collectionDrawingIssues)
{
    int ifail = ITK_ok;
    tag_t cmRel = NULLTAG;
    tag_t* solnItems = NULL;
    int solnCount = 0;
    int issueCount = 0;
    int totalLen = 1; /* null terminator */

    const char* cmRelName = "CMHasSolutionItem";
    const char* docRelName = "PLM4_Documented_By";
    tag_t docRel = NULLTAG;

    TC_write_syslog("Entering GetCollectionDrawingIssues function (two-pass)\n");

    if (collectionDrawingIssues == NULL)
        return PLM4_invalid_type;

    /* Find relation types */
    if (cmRel == NULLTAG) return PLM4_invalid_type;

    if (docRel == NULLTAG)
    {
        TC_write_syslog("GetCollectionDrawingIssues: Relation %s not found\n", docRelName);
        return PLM4_invalid_type;
    }

    /* Get all solution items */

    if (solnCount == 0)
    {
        /* Allocate minimal buffer */
        *collectionDrawingIssues = (char*)MEM_alloc(1);
        if (*collectionDrawingIssues == NULL)
        {
            if (solnItems) MEM_free(solnItems);
            return PLM4_file_operation_failed;
        }
        (*collectionDrawingIssues)[0] = '\0';
        TC_write_syslog("GetCollectionDrawingIssues: No solution items attached\n");
        return ITK_ok;
    }

    /* Helper lambda for membership */
    auto inSolnSet = [&](tag_t t) -> bool {
        for (int i = 0; i < solnCount; ++i)
            if (solnItems[i] == t) return true;
        return false;
    };

    /* ---------------- First Pass: size calculation ---------------- */
    for (int i = 0; i < solnCount; i++)
    {
        tag_t si = solnItems[i];
        tag_t* priObjs = NULL;
        tag_t* secObjs = NULL;
        int priCount = 0;
        int secCount = 0;

        /* Ask primaries (designs that document this) */
        ifail = GRM_list_primary_objects_only(si, docRel, &priCount, &priObjs);
        if (ifail != ITK_ok)
        {
            TC_write_syslog("GetCollectionDrawingIssues: GRM_list_primary_objects error=%d\n", ifail);
            continue;
        }
        /* Ask secondaries (CDs documented by this) */
        ifail = GRM_list_secondary_objects_only(si, docRel, &secCount, &secObjs);
        if (ifail != ITK_ok)
        {
            TC_write_syslog("GetCollectionDrawingIssues: GRM_list_secondary_objects error=%d\n", ifail);
            if (priObjs) MEM_free(priObjs);
            continue;
        }

        bool isPrimary = (secCount > 0);
        bool isSecondary = (priCount > 0);

        char* siString = NULL;

        if (isPrimary)
        {
            /* Validate each attached CD is in ECO */
            for (int s = 0; s < secCount; s++)
            {
                tag_t cd = secObjs[s];
                if (!inSolnSet(cd))
                {
                    char* cdString = NULL;
                    int lineLen = snprintf(NULL, 0,
                        "  %d. %s - Missing CD %s\n",
                        issueCount + 1,
                        siString ? siString : "Unknown",
                        cdString ? cdString : "Unknown");
                    totalLen += lineLen;
                    issueCount++;
                    if (cdString) MEM_free(cdString);
                }
            }
        }

        if (isSecondary)
        {
            /* Check latest revision */
            if (_isLatestRevision(si) == FALSE)
            {
                int lineLen = snprintf(NULL, 0,
                    "  %d. %s - CD not a latest revision\n",
                    issueCount + 1,
                    siString ? siString : "Unknown");
                totalLen += lineLen;
                issueCount++;
            }
        }

        if (siString) MEM_free(siString);
        if (priObjs) MEM_free(priObjs);
        if (secObjs) MEM_free(secObjs);
    }

    if (issueCount == 0)
        totalLen = 1;

    /* ---------------- Allocate Buffer ---------------- */
    *collectionDrawingIssues = (char*)MEM_alloc(totalLen);
    if (*collectionDrawingIssues == NULL)
    {
        if (solnItems) MEM_free(solnItems);
        return PLM4_file_operation_failed;
    }
    (*collectionDrawingIssues)[0] = '\0';

    /* ---------------- Second Pass: populate ---------------- */
    if (issueCount > 0)
    {
        int currentCount = 0;
        for (int i = 0; i < solnCount; i++)
        {
            tag_t si = solnItems[i];
            tag_t* priObjs = NULL;
            tag_t* secObjs = NULL;
            int priCount = 0;
            int secCount = 0;

            if (GRM_list_primary_objects_only(si, docRel, &priCount, &priObjs) != ITK_ok)
                continue;
            if (GRM_list_secondary_objects_only(si, docRel, &secCount, &secObjs) != ITK_ok)
            {
                if (priObjs) MEM_free(priObjs);
                continue;
            }

            bool isPrimary = (secCount > 0);
            bool isSecondary = (priCount > 0);

            char* siString = NULL;

            if (isPrimary)
            {
                for (int s = 0; s < secCount; s++)
                {
                    tag_t cd = secObjs[s];
                    if (!inSolnSet(cd))
                    {
                        char* cdString = NULL;
                        char line[512];
                        snprintf(line, sizeof(line),
                            "  %d. %s - Missing CD %s\n",
                            ++currentCount,
                            siString ? siString : "Unknown",
                            cdString ? cdString : "Unknown");
                        strcat(*collectionDrawingIssues, line);
                        if (cdString) MEM_free(cdString);
                    }
                }
            }

            if (isSecondary)
            {
                if (_isLatestRevision(si) == FALSE)
                {
                    char line[512];
                    snprintf(line, sizeof(line),
                        "  %d. %s - CD not a latest revision\n",
                        ++currentCount,
                        siString ? siString : "Unknown");
                    strcat(*collectionDrawingIssues, line);
                }
            }

            if (siString) MEM_free(siString);
            if (priObjs) MEM_free(priObjs);
            if (secObjs) MEM_free(secObjs);
        }
    }

    if (solnItems) MEM_free(solnItems);

    TC_write_syslog("Exiting GetCollectionDrawingIssues function (two-pass), found %d collection drawing issues\n", issueCount);
    return ifail;
}
